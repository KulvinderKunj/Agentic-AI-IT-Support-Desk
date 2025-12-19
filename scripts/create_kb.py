import pandas as pd
import time
from openai import OpenAI
import os
from pathlib import Path
from dotenv import load_dotenv

# ————— CONFIG ————— #
INPUT_CSV = "../assets/data/tickets.csv"
OUTPUT_TSV = "../assets/data/converted_tickets.tsv"
MAX_PER_RUN = 140        # daily safe batch
SLEEP_SECONDS = 4.5
# ———————————— #

# Load .env
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GITHUB_MODELS_API_KEY")
if not API_KEY:
    raise Exception("Missing GITHUB_MODELS_API_KEY in .env!")

# GitHub Models client
client = OpenAI(
    api_key=API_KEY,
    base_url="https://models.github.ai/inference"
)

PROMPT_TEMPLATE = """
You are a corporate IT support SOP writer. Convert the ticket into a structured SOP output.

Ticket:
Subject: {subject}
Description: {description}
Priority: {priority}
Category: {category}
Requester: {requester}

Produce the exact following structure:

# <Title>

## Problem
## Symptoms
## Preconditions
## Resolution Steps
## Do Not
## Escalation Criteria
## Tags

Use corporate tone and concise bullets or numbered steps.
"""

def call_gpt(ticket_data: dict) -> str:
    prompt = PROMPT_TEMPLATE.format(**ticket_data)

    response = client.chat.completions.create(
        model="openai/gpt-4.1-mini",
        messages=[
            {"role": "system", "content": "You are a corporate IT support SOP writer."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=450,
        temperature=0.2,
    )

    return response.choices[0].message.content.strip()


def main():
    # Load CSV
    df = pd.read_csv(INPUT_CSV)

    # Load existing outputs if any
    if Path(OUTPUT_TSV).exists():
        out_df = pd.read_csv(OUTPUT_TSV, sep="\t")
        processed_ids = set(out_df["id"])
    else:
        out_df = pd.DataFrame(columns=["id", "converted_sop"])
        processed_ids = set()

    outputs = out_df.to_dict("records")  # start with existing

    processed_count = 0
    for idx, row in df.iterrows():
        ticket_id = row.get("id", idx)
        if ticket_id in processed_ids:
            continue  # skip already processed

        if processed_count >= MAX_PER_RUN:
            print(f"\nReached MAX_PER_RUN ({MAX_PER_RUN}). Stop and resume later.")
            break

        ticket_data = {
            "subject": row.get("subject", ""),
            "description": row.get("description", ""),
            "priority": row.get("priority", ""),
            "category": row.get("category", ""),
            "requester": row.get("requesterEmail", "")
        }

        try:
            print(f"Processing {idx + 1}/{len(df)}: {ticket_data['subject'][:60]}…")
            sop_text = call_gpt(ticket_data)

            outputs.append({
                "id": ticket_id,
                "converted_sop": sop_text
            })

            # Save after each ticket to avoid data loss
            pd.DataFrame(outputs).to_csv(OUTPUT_TSV, sep="\t", index=False)

            processed_count += 1
            time.sleep(SLEEP_SECONDS)

        except Exception as e:
            print("Error for row", idx, e)
            outputs.append({"id": ticket_id, "converted_sop": "ERROR"})
            pd.DataFrame(outputs).to_csv(OUTPUT_TSV, sep="\t", index=False)

    print(f"\nDone! Saved to {OUTPUT_TSV}. Processed {processed_count} tickets this run.")


if __name__ == "__main__":
    main()
