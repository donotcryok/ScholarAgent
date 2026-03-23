"""
PDF 解析服务
使用 pdfplumber 提取文本，GLM-5 大模型提取元数据
"""
import os
import tempfile
from typing import Dict, Any, Optional, List
from loguru import logger

# PDF 解析库
try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    logger.warning("pdfplumber 未安装，PDF 解析功能不可用")

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logger.warning("PyMuPDF 未安装，将使用 pdfplumber")


class PDFParserService:
    """PDF 论文解析服务"""
    
    def __init__(self, glm_api_key: str = None, glm_base_url: str = None, glm_model: str = "glm-5"):
        self.glm_api_key = glm_api_key
        self.glm_base_url = glm_base_url or "https://aihub.arcsysu.cn/v1"
        self.glm_model = glm_model
    
    def extract_text_from_pdf(self, file_path: str, max_pages: int = 3) -> str:
        """
        从 PDF 提取文本
        优先使用 PyMuPDF，其次 pdfplumber
        """
        text = ""
        
        # 尝试 PyMuPDF
        if PYMUPDF_AVAILABLE:
            try:
                doc = fitz.open(file_path)
                for page_num in range(min(max_pages, len(doc))):
                    page = doc[page_num]
                    text += page.get_text()
                doc.close()
                if text.strip():
                    logger.info(f"[PDFParser] PyMuPDF 提取了 {len(text)} 字符")
                    return text
            except Exception as e:
                logger.warning(f"[PDFParser] PyMuPDF 提取失败: {e}")
        
        # 尝试 pdfplumber
        if PDFPLUMBER_AVAILABLE:
            try:
                with pdfplumber.open(file_path) as pdf:
                    for page_num in range(min(max_pages, len(pdf.pages))):
                        page = pdf.pages[page_num]
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                if text.strip():
                    logger.info(f"[PDFParser] pdfplumber 提取了 {len(text)} 字符")
                    return text
            except Exception as e:
                logger.warning(f"[PDFParser] pdfplumber 提取失败: {e}")
        
        logger.error("[PDFParser] 无法提取 PDF 文本")
        return ""
    
    async def extract_metadata_with_llm(self, text: str, filename: str = "") -> Dict[str, Any]:
        """
        使用 LLM 从 PDF 文本中提取元数据
        """
        if not self.glm_api_key:
            logger.warning("[PDFParser] GLM API Key 未配置")
            return self._build_basic_metadata(text, filename)
        
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(
                api_key=self.glm_api_key,
                base_url=self.glm_base_url
            )
            
            # 截取文本（避免超出 token 限制）
            max_chars = 3000
            truncated_text = text[:max_chars] if len(text) > max_chars else text
            
            prompt = f"""请从以下论文 PDF 文本中提取元数据。

文件名: {filename}
PDF 文本内容:
{truncated_text}

请返回一个 JSON 对象，包含以下字段：
1. title: 论文标题（完整、准确）
2. year: 发表年份（整数，如果无法确定填 null）
3. venue: 发表会议/期刊全称（不要缩写，如果无法确定填 null）
4. authors: 作者列表（对象数组，每个对象包含 name, is_first_author, is_corresponding_author）
5. abstract: 摘要（如果有的话）
6. ccf_rank: CCF 评级（A/B/C，如果无法确定请填 null，不要填"未识别"）
7. core_rank: CORE 评级（A*/A/B/C，如果无法确定请填 null，不要填"未识别"）
8. research_fields: 研究领域标签（字符串数组）
9. doi: DOI 号（如果有的话）

【重要规则】
- 如果无法确定某个字段，必须返回 null，不要返回"未识别"、"Unknown"等字符串
- 作者列表第一位通常是第一作者，is_first_author = true
- 最后一位作者或带星号的通常是通讯作者，is_corresponding_author = true

请只返回 JSON，不要有其他文字。"""

            response = await client.chat.completions.create(
                model=self.glm_model,
                messages=[
                    {"role": "system", "content": "你是一个学术论文元数据提取专家。请准确提取论文信息，返回 JSON 格式。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            content = response.choices[0].message.content
            metadata = self._extract_json_from_response(content)
            
            if metadata:
                logger.info(f"[PDFParser] LLM 提取成功: {metadata.get('title', '')[:50]}")
                return metadata
            
        except Exception as e:
            logger.error(f"[PDFParser] LLM 提取失败: {e}")
        
        return self._build_basic_metadata(text, filename)
    
    def _extract_json_from_response(self, content: str) -> Optional[Dict[str, Any]]:
        """从 LLM 响应中提取 JSON"""
        import json
        import re
        
        # 尝试直接解析
        try:
            return json.loads(content)
        except:
            pass
        
        # 尝试提取 JSON 块
        patterns = [
            r'```json\s*([\s\S]*?)\s*```',
            r'```\s*([\s\S]*?)\s*```',
            r'\{[\s\S]*\}'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                try:
                    json_str = match.group(1) if '```' in pattern else match.group(0)
                    return json.loads(json_str)
                except:
                    continue
        
        return None
    
    def _build_basic_metadata(self, text: str, filename: str) -> Dict[str, Any]:
        """构建基础元数据（无 LLM 时使用）"""
        # 尝试从文件名提取标题
        title = filename.replace('.pdf', '').replace('.PDF', '').replace('_', ' ')
        
        return {
            "title": title,
            "year": None,
            "venue": None,
            "authors": [],
            "abstract": text[:500] if text else None,
            "ccf_rank": None,
            "core_rank": None,
            "research_fields": [],
            "doi": None
        }
    
    async def parse_pdf_file(self, file_path: str, filename: str = "") -> Dict[str, Any]:
        """
        解析 PDF 文件，提取元数据
        """
        logger.info(f"[PDFParser] 开始解析 PDF: {filename}")
        
        # 提取文本
        text = self.extract_text_from_pdf(file_path)
        
        if not text:
            logger.warning(f"[PDFParser] 无法从 PDF 提取文本: {filename}")
            return {
                "success": False,
                "error": "无法从 PDF 提取文本",
                "metadata": self._build_basic_metadata("", filename)
            }
        
        # 使用 LLM 提取元数据
        metadata = await self.extract_metadata_with_llm(text, filename)
        
        return {
            "success": True,
            "metadata": metadata,
            "text_preview": text[:500]
        }
    
    async def parse_pdf_bytes(self, file_bytes: bytes, filename: str = "") -> Dict[str, Any]:
        """
        解析 PDF 字节流
        """
        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name
        
        try:
            result = await self.parse_pdf_file(tmp_path, filename)
            return result
        finally:
            # 清理临时文件
            try:
                os.unlink(tmp_path)
            except:
                pass


# 便捷函数
async def parse_pdf_upload(file_bytes: bytes, filename: str, glm_api_key: str = None, glm_base_url: str = None) -> Dict[str, Any]:
    """
    解析上传的 PDF 文件
    """
    service = PDFParserService(glm_api_key=glm_api_key, glm_base_url=glm_base_url)
    return await service.parse_pdf_bytes(file_bytes, filename)