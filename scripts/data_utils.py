import json
import csv
import re

def clean_bullets(text):
    """Helper to convert block text into a list of cleaned bullet points."""
    if not text: return []
    # Splits by newline and removes markdown characters like -, *, or numbers like 1.
    lines = text.split('\n')
    return [re.sub(r'^[\s\-\*\d\.]+', '', line).strip() for line in lines if line.strip()]

def parse_sop_text(sop_text):
    """Parses the markdown inside the TSV column into structured fields."""
    
    # Extract title (The first # header)
    title_match = re.search(r'^# (.*)', sop_text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else "Untitled"

    # Helper function to extract text between ## headers
    def get_section(header):
        # Matches ## Header Name followed by any content until the next ## or end of string
        pattern = rf'## {header}\n(.*?)(?=\n##|\Z)'
        match = re.search(pattern, sop_text, re.DOTALL | re.IGNORECASE)
        return match.group(1).strip() if match else ""

    return {
        "metadata": {
            "title": title,
            "category": "IT Support",
            "tags": [tag.strip() for tag in get_section("Tags").split(',')] if get_section("Tags") else []
        },
        "content": {
            "problem": get_section("Problem"),
            "symptoms": clean_bullets(get_section("Symptoms")),
            "preconditions": clean_bullets(get_section("Preconditions")),
            "resolution_steps": clean_bullets(get_section("Resolution Steps")),
            "policy_guards": {
                "do_not": clean_bullets(get_section("Do Not")),
                "escalation_criteria": clean_bullets(get_section("Escalation Criteria"))
            }
        }
    }

def convert_tsv_to_json(input_file, output_file):
    kb_articles = []
    
    with open(input_file, 'r', encoding='utf-8') as f:
        # Use csv reader with tab delimiter to handle the quoted SOPs properly
        reader = csv.reader(f, delimiter='\t')
        
        # Skip header if it exists
        first_row = next(reader)
        # If the first row isn't a header but a ticket, process it
        if not (first_row[0] == "id" or "converted_sop" in first_row):
            kb_articles.append(parse_sop_text(first_row[1]))

        for row in reader:
            if len(row) < 2:
                continue
            # row[0] is the ID (which we skip), row[1] is the full SOP text
            sop_content = row[1]
            kb_articles.append(parse_sop_text(sop_content))

    result = {"kb_articles": kb_articles}
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=4)
        
    print(f"✅ Successfully converted {len(kb_articles)} articles to JSON.")

if __name__ == "__main__":
    convert_tsv_to_json('../assets/data/converted_tickets.tsv', '../assets/kb/knowledge_base.json')