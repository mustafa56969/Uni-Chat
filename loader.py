import glob
import os
import re

EXCLUDED = {"requirements.txt"}


def list_txt_files(data_dir: str) -> list[str]:
    files = glob.glob(os.path.join(data_dir, "*.txt"))
    return sorted(
        f for f in files if os.path.basename(f) not in EXCLUDED
    )


def load_datasets(data_dir: str) -> list[dict]:
    records = []
    for path in list_txt_files(data_dir):
        fname = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()

        title_match = re.search(r"\[TITLE:\s*(.+?)\]", text)
        section = title_match.group(1).strip() if title_match else fname

        qa_items = re.findall(
            r"Q:\s*(.+?)\s*\nA:\s*(.+?)(?=\n\s*Q:|\Z)",
            text,
            flags=re.DOTALL,
        )
        if qa_items:
            for q_raw, a_raw in qa_items:
                q_clean = " ".join(q_raw.strip().split())
                a_clean = " ".join(a_raw.strip().split())
                records.append(
                    {
                        "file": fname,
                        "section": section,
                        "question": q_clean,
                        "answer": a_clean,
                        "corpus_text": f"{section} {q_clean} {a_clean}",
                    }
                )
        else:
            for idx, block in enumerate(text.split("\n\n"), start=1):
                clean = " ".join(block.strip().split())
                if clean and not clean.startswith("[TITLE:"):
                    records.append(
                        {
                            "file": fname,
                            "section": section,
                            "question": f"{section} #{idx}",
                            "answer": clean,
                            "corpus_text": f"{section} {clean}",
                        }
                    )
    return records


def save_txt_file(data_dir: str, filename: str, content: str) -> str:
    safe_name = os.path.basename(filename.strip())
    if not safe_name.endswith(".txt"):
        safe_name += ".txt"
    out_path = os.path.join(data_dir, safe_name)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    return safe_name


def append_qa_to_txt(
    data_dir: str,
    filename: str,
    question: str,
    answer: str,
    title: str = "University FAQ",
) -> str:
    safe_name = os.path.basename(filename.strip())
    if not safe_name.endswith(".txt"):
        safe_name += ".txt"
    out_path = os.path.join(data_dir, safe_name)
    if not os.path.exists(out_path):
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"[TITLE: {title.strip()}]\n\n")
    with open(out_path, "a", encoding="utf-8") as f:
        f.write(f"\nQ: {question.strip()}\nA: {answer.strip()}\n")
    return safe_name
