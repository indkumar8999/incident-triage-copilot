import glob
import json
import requests

URL = "http://localhost:8080/triage"

def score_keywords(payload: dict, keywords):
    text = json.dumps(payload).lower()
    hits = sum(1 for k in keywords if k.lower() in text)
    return hits, len(keywords)

def main():
    files = sorted(glob.glob("eval/fixtures/*.json"))
    total = 0
    passed = 0

    for f in files:
        fx = json.load(open(f, "r", encoding="utf-8"))
        resp = requests.post(URL, json={"text": fx["text"]}, timeout=180).json()

        cat_ok = (resp.get("category") == fx["expected_category"])
        hits, n = score_keywords(resp, fx["expected_keywords"])
        kw_ok = hits >= max(1, n // 2)

        ok = cat_ok and kw_ok
        total += 1
        passed += 1 if ok else 0

        print(f"{fx['id']}: category={resp.get('category')} exp={fx['expected_category']} keywords={hits}/{n} => {'PASS' if ok else 'FAIL'}")

    print(f"\nTOTAL: {passed}/{total} passed")

if __name__ == "__main__":
    main()
