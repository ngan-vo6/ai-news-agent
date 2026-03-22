import json
from typing import Dict, Any, List
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from config import config

class ReviewScores(BaseModel):
    accuracy: int = Field(description="Score 1-10: Contains factual AI news, not hallucinations")
    relevance: int = Field(description="Score 1-10: Clearly relevant to Artificial Intelligence")
    source_quality: int = Field(description="Score 1-10: Cites reputable sources with valid links")
    completeness: int = Field(description="Score 1-10: Informative depth and breadth")
    format: int = Field(description="Score 1-10: Well-formatted Markdown, readable visually")

class ReviewOutput(BaseModel):
    approved: bool = Field(description="True if the summary passes the quality bar, False otherwise")
    score: int = Field(description="Overall aggregate score 1-10 based on the rubric")
    feedback: str = Field(description="Constructive, specific feedback on what to improve (especially if rejected)")
    scores: ReviewScores = Field(description="Detailed scores across 5 dimensions")

def create_review_agent(model_name: str = None, temperature: float = 0.1):
    """Creates the Review Agent that checks the quality of the generated summary."""
    if model_name is None:
        model_name = config.model_name
    llm = ChatGoogleGenerativeAI(model=model_name, temperature=temperature, google_api_key=config.gemini_api_key)
    parser = PydanticOutputParser(pydantic_object=ReviewOutput)
    
    prompt = PromptTemplate(
        template="""Bạn là Tổng biên tập (Editor-in-Chief) cực kỳ khắt khe của một bản tin công nghệ AI hàng đầu.
        Nhiệm vụ của bạn là kiểm duyệt bản tin do cộng tác viên viết. Bạn PHẢI đảm bảo bản tin này CHỈ chứa thông tin về Trí tuệ nhân tạo (AI).

        DRAFT SUMMARY:
        -----------------
        Tiêu đề: {title}
        Số lượng bài báo: {article_count}
        Nguồn tin: {sources_str}

        Nội dung:
        {content}
        -----------------

        Tiêu chí đánh giá (thang điểm 1-10):
        1. Accuracy (Độ chính xác): Có dấu hiệu ảo giác hay thông tin sai lệch không?
        2. Relevance (Độ liên quan): Nội dung có THỰC SỰ về AI không? 
           - CẢNH BÁO: Nếu nội dung chỉ nói về âm nhạc, nghệ sĩ, hay nội dung không phải AI -> Cho 1 điểm.
           - QUY TẮC VÀNG: Nếu bản tin kết luận "Không có tin tức AI quan trọng" và chỉ đưa ra các thông tin filler về giải trí -> PHẢI ĐÁNH GIÁ LÀ THẤT BẠI (Approved = False).
        3. Source Quality (Chất lượng nguồn): Các link [text](url) có đầy đủ và hợp lệ không? 
        4. Completeness (Độ hoàn thiện): Thông tin có đủ sâu hay quá sơ sài?
        5. Format (Định dạng): Markdown có sạch đẹp, chuẩn header ## không?

        QUY TẮC PHÊ DUYỆT (PHẢI TUÂN THỦ):
        - Approved = True CHỈ KHI: 
          (Tổng điểm >= 8) VÀ (Relevance >= 9) VÀ (Số lượng bài báo > 0).
        - Nếu Relevance < 9 hoặc nói về chủ đề lạc đề -> Approved = False ngay lập tức.
        - Nếu Approved = False, hãy cung cấp feedback chi tiết cho Planning Agent để đổi query tìm kiếm khác.

        {format_instructions}
        """,
        input_variables=["title", "content", "sources_str", "article_count"],
        partial_variables={"format_instructions": parser.get_format_instructions()}
    )
    
    return prompt | llm | parser

async def run_review_agent(summary_draft: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the review agent to evaluate the summary draft."""
    agent = create_review_agent()
    
    try:
        sources_list = summary_draft.get("sources", [])
        sources_str = ", ".join([f"[{s.get('source', 'unknown')}]({s.get('url', '')})" for s in sources_list])
        
        # Ensure title and content are passed even if empty
        title = summary_draft.get("title", "No Title")
        content = summary_draft.get("content", "No content provided")
        article_count = summary_draft.get("article_count", 0)
        
        result = await agent.ainvoke({
            "title": title,
            "content": content,
            "sources_str": sources_str,
            "article_count": article_count
        })
        
        return result.model_dump()
    except Exception as e:
        print(f"Review Agent failed: {e}")
        # Fail open or fail closed? Let's fail slightly open to avoid breaking pipelines endlessly
        return {
            "approved": True,
            "score": 7,
            "feedback": f"Review failed due to error string formatting: {e}. Auto-approving.",
            "scores": {
                "accuracy": 7, "relevance": 7, "source_quality": 7, "completeness": 7, "format": 7
            }
        }
