
import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

api_key = os.getenv("TAVILY_API_KEY")

client = TavilyClient(api_key=api_key)

response = client.search(
    query="The Earth revolves around the Sun",
    max_results=3
)

for result in response["results"]:
    print("\nTitle:", result["title"])
    print("URL:", result["url"])
    print("Content:", result["content"][:200])
