import json
import sqlite3
from pathlib import Path
from collector import fetch_tenders
from sentence_transformers import SentenceTransformer, util

MODEL = SentenceTransformer("all-MiniLM-L6-v2")

PROVINCES = ["Eastern Cape", "Free State", "Gauteng", "KwaZulu-Natal", "Limpopo",
             "Mpumalanga", "North West", "Northern Cape", "Western Cape"]

MUNICIPALITIES = {
    # Western Cape
    "cederberg": "Western Cape", "bergrivier": "Western Cape",
    "capewinelands": "Western Cape", "george": "Western Cape",
    "breede": "Western Cape", "overstrand": "Western Cape",
    "matzikama": "Western Cape", "knysna": "Western Cape",
    "theewaterskloof": "Western Cape", "theewaterkloof": "Western Cape",
    "oudtshoorn": "Western Cape", "stellenbosch": "Western Cape",
    "hessequa": "Western Cape", "swellendam": "Western Cape",
    "capeagulhas": "Western Cape", "mosselbay": "Western Cape",
    "kannaland": "Western Cape", "princealbert": "Western Cape",
    "swartland": "Western Cape", "capetown": "Western Cape",
    "artscape": "Western Cape", "southcapetvet": "Western Cape",
    # Northern Cape
    "umsobomvu": "Northern Cape", "gasegonyana": "Northern Cape",
    "gamagara": "Northern Cape", "solplaatje": "Northern Cape",
    "francisbaard": "Northern Cape", "ubuntulocal": "Northern Cape",
    # Eastern Cape
    "mhlontlo": "Eastern Cape", "sakhisizwe": "Eastern Cape",
    "senqu": "Eastern Cape", "mnquma": "Eastern Cape",
    "umzimvubu": "Eastern Cape", "ingquzahill": "Eastern Cape",
    "bluecraneroute": "Eastern Cape", "kouga": "Eastern Cape",
    "ndlambe": "Eastern Cape", "mandelabay": "Eastern Cape",
    "ikhala": "Eastern Cape",
    # KwaZulu-Natal
    "uthukela": "KwaZulu-Natal", "umhlabuyalingana": "KwaZulu-Natal",
    "inkosilangalibalele": "KwaZulu-Natal", "ethekwini": "KwaZulu-Natal",
    "umlalazi": "KwaZulu-Natal", "umzimkhulu": "KwaZulu-Natal",
    "alfredduma": "KwaZulu-Natal", "dannhauser": "KwaZulu-Natal",
    "kwadukuza": "KwaZulu-Natal", "umzinyathi": "KwaZulu-Natal",
    "ilembe": "KwaZulu-Natal", "raynkonyeni": "KwaZulu-Natal",
    "umkhanyakude": "KwaZulu-Natal", "msunduzi": "KwaZulu-Natal",
    "isimangaliso": "KwaZulu-Natal", "moseskotaneinstitute": "KwaZulu-Natal",
    # Mpumalanga
    "nkomazi": "Mpumalanga", "govanmbeki": "Mpumalanga",
    "ehlanzeni": "Mpumalanga", "gertsibande": "Mpumalanga",
    "mbombela": "Mpumalanga", "mkhondo": "Mpumalanga",
    # Limpopo
    "thulamela": "Limpopo", "mogalakwena": "Limpopo", "thabazimbi": "Limpopo",
    # Free State
    "tswelopele": "Free State", "moqhaka": "Free State",
    "phumelela": "Free State", "bloemfontein": "Free State",
    # North West
    "jbmarks": "North West",
    # Gauteng
    "johannesburg": "Gauteng", "tshwane": "Gauteng",
    "ekurhuleni": "Gauteng", "ekurhuieni": "Gauteng",
    "cradleofhumankind": "Gauteng",
}


def squash(text):
    return text.lower().replace("-", "").replace(" ", "")


def get_province(buyer_name):
    for province in PROVINCES:
        if squash(province) in squash(buyer_name):
            return province
    for key, value in MUNICIPALITIES.items():
        if key in squash(buyer_name):
            return value
    return "National"


def flatten(release):
    buyer_name = release["buyer"]["name"]
    description = release["tender"]["description"]

    province = get_province(buyer_name)
    if province == "National":
        province = get_province(description)

    return {
        "ocid": release["ocid"],
        "title": release["tender"]["title"],
        "status": release["tender"]["status"],
        "description": description,
        "buyer": buyer_name,
        "closing_date": release["tender"]["tenderPeriod"]["endDate"],
        "category": release["tender"]["mainProcurementCategory"],
        "province": province,
    }


def search_tenders(keyword, province, today):
    conn = sqlite3.connect(Path(__file__).parent / "tenders.db")
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT buyer, province, closing_date, description FROM tenders "
        "WHERE closing_date > ? "
        "AND status = 'active' "
        "AND (province = ? OR province = 'National')",
        (today, province),
    ).fetchall()
    conn.close()
    results = [dict(row) for row in rows]
    if not results:
        return []

    query = MODEL.encode(keyword)
    texts = MODEL.encode([r["description"] for r in results])
    scores = util.cos_sim(query, texts)[0]

    for r, score in zip(results, scores):
        r["score"] = round(float(score), 2)

    results = [r for r in results if r["score"] >= 0.3]
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:10]

if __name__ == "__main__":
    releases = fetch_tenders("2026-12-01", "2026-12-24")

    if  releases is None:
        print("API down, using the downloaded file")
        with open("01072026.json", encoding="utf-8") as f:
            releases = json.load(f)["Releases"]

    conn = sqlite3.connect("tenders.db")

    releases = sorted(releases, key=lambda r: r["date"])

    for release in releases:
        row = flatten(release)
        conn.execute(
            "INSERT OR REPLACE INTO tenders VALUES "
            "(:ocid, :title, :status, :description, :buyer, :closing_date, :category, :province)",
            row,
        )
    conn.commit()
    conn.close()
