import json
from typing import Dict, Any, List
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from config import config

class SummarizerOutput(BaseModel):
    title: str = Field(description="The overall title for the newsletter/summary")
    content: str = Field(description="The complete markdown-formatted summary content")
    sources: List[Dict[str, str]] = Field(description="List of sources used, each with 'title', 'url', and 'source' string keys")
    article_count: int = Field(description="Total number of discrete news items covered")
    language: str = Field(description="The language of the summary")

def create_summarizer_agent(model_name: str = None, temperature: float = 0.3):
    """Creates the Summarizer Agent that synthesizes search and scrape data."""
    if model_name is None:
        model_name = config.model_name
    llm = ChatGoogleGenerativeAI(model=model_name, temperature=temperature, google_api_key=config.gemini_api_key)
    parser = PydanticOutputParser(pydantic_object=SummarizerOutput)
    
    prompt = PromptTemplate(
        template="""You are an Expert AI Tech Journalist and Editor.
Your task is to synthesize raw search results and scraped article content into a high-quality, engaging daily newsletter.

Date: {date}
Language: {language}

RAW DATA:
{formatted_input_data}

Instructions for the Newsletter:
1. Review all the provided information and select the 3-5 most important, distinct, and impactful AI news items.
2. Ignore duplicates and low-quality/fluff content.
3. Write a compelling title for the entire newsletter.
4. For each selected news item, write a concise, informative summary (2-3 sentences).
5. Format the newsletter strictly in Markdown. Use headers (##) for each news item.
6. Provide specific URLs back to the original source using Markdown links: [Read more](url)
7. Make the tone professional but accessible. Include relevant emojis to make it engaging if appropriate.

If the input_data is empty or contains no useful information, generate a polite message stating that there was no significant breaking AI news found today.

{format_instructions}

Feedback from a previous review attempt (if any - you must address these!):
{feedback}
""",
        input_variables=["date", "language", "formatted_input_data", "feedback"],
        partial_variables={"format_instructions": parser.get_format_instructions()}
    )
    
    return prompt | llm | parser

async def run_summarizer_agent(input_data: Dict[str, Any], feedback: str = "") -> Dict[str, Any]:
    """Execute the summarizer agent, optionally with feedback for revision."""
    agent = create_summarizer_agent()
    
    search_results = input_data.get("search_results", [])
    scraped_content = input_data.get("scraped_content", [])
    
    # Check if empty
    if not search_results and not scraped_content:
        # Construct empty output
        date = input_data.get('date', '')
        return {
            "title": f"Bản Tin AI - {date}",
            "content": f"# Bản Tin AI Hàng Ngày - {date}\n\nKhông có sự kiện AI đáng chú ý nào được ghi nhận hôm nay.",
            "sources": [],
            "article_count": 0,
            "language": input_data.get("language", "vi")
        }
        
    # Format the input data to prevent prompt bloat
    formatted_data = []
    
    # Correlate search results with scraped content where possible
    for result in search_results:
        url = result.get("link", "")
        # Find matching scraped content
        scrape_data = next((s for s in scraped_content if s.get("url") == url and s.get("success")), None)
        
        item_text = f"Title: {result.get('title')}\nURL: {url}\nSource: {result.get('source')}\nSnippet: {result.get('snippet')}\n"
        if scrape_data and scrape_data.get("content"):
            content = scrape_data["content"]
            # Limit content size per article to avoid context window explosion
            item_text += f"Full Content Excerpt: {content[:1000]}...\n"
            
        formatted_data.append(item_text)
        
    formatted_data_str = "\n---\n".join(formatted_data)
    
    # Safety cut-off for the whole prompt
    if len(formatted_data_str) > 80000:
        formatted_data_str = formatted_data_str[:80000] + "\n...[Remaining Data Truncated]..."
        
    try:
        result = await agent.ainvoke({
            "date": input_data.get("date", ""),
            "language": input_data.get("language", "vi"),
            "formatted_input_data": formatted_data_str,
            "feedback": feedback if feedback else "None"
        })
        return result.model_dump()
    except Exception as e:
        print(f"Summarizer Agent failed: {e}")
        # Return fallback
        return {
            "title": "Error generating summary",
            "content": f"Failed to generate summary due to an error: {e}",
            "sources": [],
            "article_count": 0,
            "language": "en"
        }
