import io
import logging
from docx import Document
from docx.shared import Pt
from pptx import Presentation
from pptx.util import Inches
from services.ai_clients import create_ai_client

logger = logging.getLogger(__name__)

async def generate_document_content(topic: str, doc_type: str, style: str, ai_provider: str) -> str:
    """
    Генерирует текст для документа или презентации через выбранного провайдера.
    """
    client = create_ai_client(ai_provider)

    if doc_type == "docx":
        prompt = (
            f"Создай структурированный текст на тему: {topic}. "
            f"Стиль: {style}. Включи заголовок, подзаголовки и вывод. "
            "Используй markdown-подобную разметку: # Заголовок, ## Подзаголовок, обычный текст."
        )
    else:
        prompt = (
            f"Создай план презентации на тему: {topic}. "
            f"Опиши 5-7 слайдов. Для каждого слайда укажи заголовок и краткое содержание (2-3 предложения). "
            "Формат: Слайд 1: Заголовок\nСодержание\n\nСлайд 2: ..."
        )

    try:
        if ai_provider == "claude":
            # У Claude свой API
            resp = await client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=2000,
                system="Ты профессиональный копирайтер.",
                messages=[{"role": "user", "content": prompt}],
            )
            return resp.content[0].text
        else:
            model = "gpt-4o-mini" if ai_provider == "openai" else "qwen2.5:3b"
            resp = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2000,
            )
            return resp.choices[0].message.content
    except Exception as e:
        logger.error(f"AI generation error: {e}")
        raise


async def create_docx(content: str, topic: str) -> io.BytesIO:
    doc = Document()
    doc.styles['Normal'].font.size = Pt(12)

    lines = content.split('\n')
    for line in lines:
        line = line.strip()
        if line.startswith('# '):
            doc.add_heading(line[2:], level=1)
        elif line.startswith('## '):
            doc.add_heading(line[3:], level=2)
        else:
            doc.add_paragraph(line)

    file_stream = io.BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)
    return file_stream


async def create_pptx(content: str, topic: str) -> io.BytesIO:
    prs = Presentation()
    slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = topic

    slides_content = content.split('\n\n')
    for block in slides_content:
        if not block.strip():
            continue
        lines = [l.strip() for l in block.strip().split('\n') if l.strip()]
        if not lines:
            continue
        title = lines[0].replace("Слайд ", "").split(":", 1)[-1].strip()
        body = '\n'.join(lines[1:]) if len(lines) > 1 else ""

        slide_layout = prs.slide_layouts[1]
        slide = prs.slides.add_slide(slide_layout)
        slide.shapes.title.text = title
        slide.shapes.placeholders[1].text = body

    file_stream = io.BytesIO()
    prs.save(file_stream)
    file_stream.seek(0)
    return file_stream