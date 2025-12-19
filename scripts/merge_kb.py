import json

def repair_and_merge():
    # 1. Load raw knowledge_base.json
    with open('../assets/kb/knowledge_base.json', 'r', encoding='utf-8') as f:
        content = f.read()

    # The 'Extra Data' error means there are multiple JSON blocks. 
    # We use raw_decode to find the first block (The 127 articles).
    decoder = json.JSONDecoder()
    master_kb_obj, index = decoder.raw_decode(content)
    articles_127 = master_kb_obj.get("kb_articles", [])

    # 2. Load comman.json (The 23 common issues)
    with open('../assets/kb/comman.json', 'r', encoding='utf-8') as f:
        comman_list = json.load(f)

    # 3. Combine them into one clean list
    # comman.json is a simple list [], so we extend the main list
    final_list = articles_127 + comman_list

    # 4. Save as a single, valid JSON object
    with open('master_kb.json', 'w', encoding='utf-8') as f:
        json.dump({"kb_articles": final_list}, f, indent=4)

    print(f"✅ Repaired and Merged!")
    print(f"Total articles in master_kb.json: {len(final_list)}")

if __name__ == "__main__":
    repair_and_merge()