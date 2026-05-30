#2. 文档解析
from pypdf import PdfReader
from docx import Document
import markdown
from bs4 import BeautifulSoup
import os

#一页一页读 PDF，把每一页的文字 + 页码都提取出来。
def parse_pdf(file_path: str):
    reader = PdfReader(file_path)
    pages = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages.append({
            "page": i + 1,
            "content": text.strip()
        })

    return pages


def parse_docx(file_path: str):
    doc = Document(file_path)
    """提取所有非空白段落的文本，并用换行符 \n 将它们拼接成一个完整的字符串。"""
    text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])

    return [{
        "page": None,
        "content": text
    }]


def parse_md(file_path: str):
    with open(file_path, "r", encoding="utf-8") as f:
        md_text = f.read()
    """
    将 Markdown 格式的文本转换为 HTML 字符串。
    例如：# 标题 → <h1>标题</h1>   ，  **加粗** → <strong>加粗</strong>  。
    """
    html = markdown.markdown(md_text)

    """BeautifulSoup 会将 HTML 字符串解析成一个树形结构对象 soup，便于我们查找或提取内容。"""
    soup = BeautifulSoup(html, "html.parser")
    """遍历 HTML 树中的所有文本节点，并用你指定的分隔符（这里为 "\n"）拼接它们。
        对于不同块级元素（如 <h1>、<p>、<li>、<blockquote>）内的文本，它会自动插入换行符。"""
    text = soup.get_text("\n")

    return [{
        "page": None,
        "content": text
    }]


def parse_txt(file_path: str):
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()

    return [{
        "page": None,
        "content": text
    }]


def parse_file(file_path: str):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        return parse_pdf(file_path)
    elif ext == ".docx":
        return parse_docx(file_path)
    elif ext == ".md":
        return parse_md(file_path)
    elif ext == ".txt":
        return parse_txt(file_path)
    else:
        raise ValueError(f"不支持的文件类型：{ext}")

"""
metadata = {
    "document_id": document_id,
    "filename": filename,
    "page": page,
    "chunk_index": i
}"""