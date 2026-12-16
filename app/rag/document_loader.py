import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY_DIR = ROOT / "data" / "policies"


def load_policy_documents():
    chunks = []

    for file in sorted(POLICY_DIR.glob("*.md")):
        content = file.read_text(encoding="utf-8-sig")

        title = content.splitlines()[0].lstrip("# ").strip()

        policy_match = re.search(r"Policy ID:\s*(\S+)", content)

        if not policy_match:
            raise ValueError(f"Missing policy ID in {file.name}")

        policy_id = policy_match.group(1)

        sections = re.split(r"(?m)^## ", content)[1:]

        for section in sections:
            lines = section.strip().splitlines()

            heading = lines[0].strip()
            body = " ".join(lines[1:]).strip()

            if not body:
                continue

            chunks.append({
                "id": f"{policy_id}-{heading.split('.')[0]}",
                "text": f"{title}\n{heading}\n{body}",
                "metadata": {
                    "source": file.name,
                    "policy_id": policy_id,
                    "title": title,
                    "section": heading,
                    "category": policy_id.split("-")[0]
                }
            })

    return chunks


if __name__ == "__main__":
    documents = load_policy_documents()

    print("Total chunks:", len(documents))

    if documents:
        print("\nSample chunk:")
        print(documents[0])