import json
from typing import Dict, Any, List
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from config import config

class SearchQuery(BaseModel):
    query: str = Field(description="The exact search string to send to Google")
    priority: str = Field(description="Priority of the query: 'high', 'medium', or 'low'")
    max_results: int = Field(description="Maximum number of results to fetch for this query (typically 3-5)")

class PlanningOutput(BaseModel):
    queries: List[SearchQuery] = Field(description="List of optimal search queries")
    focus_areas: List[str] = Field(description="Key topics or areas of focus for today's summary")
    urls_to_scrape: List[str] = Field(description="Specific URLs (if any) to scrape directly", default_factory=list)

def create_planning_agent(model_name: str = None, temperature: float = 0.2):
    """
    Creates the Planning Agent which analyzes topics and generates optimal search queries.
    """
    if model_name is None:
        model_name = config.model_name
    llm = ChatGoogleGenerativeAI(model=model_name, temperature=temperature, google_api_key=config.gemini_api_key)
    parser = PydanticOutputParser(pydantic_object=PlanningOutput)
    
    prompt = PromptTemplate(
        template="""Bạn là AI News Planning Agent chuyên về **nghiên cứu AI (AI Research)**. 
        Nhiệm vụ của bạn là tìm ra các **paper (bài báo khoa học)** và thông báo nghiên cứu đột phá trong **7 ngày qua**.

        Ngày hiện tại: {date}
        Chủ đề mặc định: {default_topics}
        Số lượng query tối đa: {max_queries}
        Ngôn ngữ yêu cầu: {language}

        Chiến lược bắt buộc:
        1. **Ưu tiên ArXiv**: Tạo ít nhất 2 query sử dụng `site:arxiv.org` kết hợp với các từ khóa chuyên sâu như "Transformer", "LLM", "Diffusion", "Reasoning", "SOTA", "after:2026-03-15".
        2. **Nguồn Nghiên cứu Uy tín**: Google DeepMind Blog, OpenAI Research, Anthropic News, Meta AI Blog, Hugging Face Papers.
        3. **Loại bỏ Junk**: KHÔNG lấy link từ mạng xã hội, báo lá cải (social media), youtube, spotify. SỰ DỤNG `-site:youtube.com -site:spotify.com`.
        4. **Ngôn ngữ**: Query bằng tiếng Anh (vì paper hầu hết là tiếng Anh) để có kết quả chính xác nhất.

        {format_instructions}
        """,
        input_variables=["date", "default_topics", "max_queries", "language"],
        partial_variables={"format_instructions": parser.get_format_instructions()}
    )
    
    # Return the LCEL chain
    return prompt | llm | parser

async def run_planning_agent(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the planning agent with given input."""
    agent = create_planning_agent()
    
    # Ensure default topics are formatted as a string list
    topics = input_data.get("default_topics", [])
    topics_str = "\n".join([f"- {t}" for t in topics]) if topics else "- AI News"
    
    result = await agent.ainvoke({
        "date": input_data.get("date", ""),
        "language": input_data.get("language", "vi"),
        "max_queries": input_data.get("max_queries", 5),
        "default_topics": topics_str
    })
    
    # Convert Pydantic object to dict
    return result.model_dump()
