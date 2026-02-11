from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from apify_client import ApifyClient
import os
import json
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="LinkedIn Profile Scraper API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the ApifyClient with your API token
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN")
APIFY_ACTOR_ID = os.getenv("APIFY_ACTOR_ID", "PEgClm7RgRD7YO94b")

# LinkedIn cookies for authentication
LINKEDIN_COOKIES = json.loads(os.getenv("LINKEDIN_COOKIES", "[]"))


class ScrapeRequest(BaseModel):
    linkedin_url: str


def scrape_profile(linkedin_url: str) -> list[dict]:
    """Scrape a LinkedIn profile using Apify and return the results."""
    client = ApifyClient(APIFY_API_TOKEN)

    run_input = {
        "cookie": LINKEDIN_COOKIES,
        "urls": [linkedin_url],
        "userAgent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
        "scrapeCompany": False,
        "minDelay": 15,
        "maxDelay": 60,
        "proxy": {
            "useApifyProxy": True,
            "apifyProxyGroups": [],
            "apifyProxyCountry": "US",
        },
        "findContacts": False,
    }

    run = client.actor(APIFY_ACTOR_ID).call(run_input=run_input)

    results = []
    for item in client.dataset(run["defaultDatasetId"]).iterate_items():
        results.append(item)

    return results


@app.get("/")
def health_check():
    return {"status": "ok", "message": "LinkedIn Profile Scraper API"}


@app.post("/scrape")
def scrape(request: ScrapeRequest):
    """
    Scrape a LinkedIn profile.

    Send a POST request with JSON body:
    ```
    { "linkedin_url": "https://www.linkedin.com/in/username/" }
    ```
    """
    if "linkedin.com/in/" not in request.linkedin_url:
        raise HTTPException(
            status_code=400,
            detail="Invalid URL. Must be a LinkedIn profile URL (e.g. https://www.linkedin.com/in/username/)"
        )

    try:
        results = scrape_profile(request.linkedin_url)
        if not results:
            raise HTTPException(status_code=404, detail="No profile data found")
        return {"success": True, "data": results}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)