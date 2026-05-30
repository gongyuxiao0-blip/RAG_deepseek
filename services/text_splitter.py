#3. 文档切片
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_pages_to_chunks(pages, chunk_size=800, chunk_overlap=120):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, # 每块最多 800 字
        chunk_overlap=chunk_overlap, # 块之间重叠 120 字
        separators=["\n\n", "\n", "。", "！", "？", ".", " ", ""] # 按什么符号切割（换行、句号、感叹号等）
    )

    chunks = []

    for page in pages:
        page_num = page["page"]
        content = page["content"]

        split_texts = splitter.split_text(content)

        for text in split_texts:
            if text.strip():
                chunks.append({
                    "content": text.strip(),
                    "page": page_num
                })

    return chunks