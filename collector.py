import requests

BASE_URL = "https://ocds-api.etenders.gov.za/api/OCDSReleases"


def fetch_tenders(date_from, date_to, page=1, page_size=50):
    url = f"{BASE_URL}?PageNumber={page}&PageSize={page_size}&dateFrom={date_from}&dateTo={date_to}"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            print(f"Server returned {response.status_code}: {response.text[:200]}")
            return None
        return response.json()["releases"]
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        return None

if __name__ == "__main__":
    releases = fetch_tenders("2025-8-15", "2025-08-20")

    if releases is None:
        print("No data this run.")
    else:
        print(f"Got {len(releases)} releases")
        print(releases[0]["tender"]["title"])