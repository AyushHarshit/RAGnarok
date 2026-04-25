from langchain_text_splitters import RecursiveCharacterTextSplitter


def make_splitter(chunk_size: int, chunk_overlap: int) -> RecursiveCharacterTextSplitter:
    # chunk_size is interpreted as ~tokens; we approximate with characters
    # (~4 chars/token) so 500 tokens ≈ 2000 chars.
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size * 4,
        chunk_overlap=chunk_overlap * 4,
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    splitter = make_splitter(chunk_size, chunk_overlap)
    return [c.strip() for c in splitter.split_text(text) if c.strip()]
