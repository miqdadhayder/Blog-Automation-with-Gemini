import os
import sys

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google import genai
from google.genai import types


# ============================================================
# SETTINGS
# ============================================================

SCOPES = ["https://www.googleapis.com/auth/blogger"]

# Gemini model
GEMINI_MODEL = "gemini-3.7-flash"


# ============================================================
# CHECK GEMINI API KEY
# ============================================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    print("\nERROR: GEMINI_API_KEY was not found.")
    print("Make sure you have added your Gemini API key to Windows.")
    print("Example:")
    print('setx GEMINI_API_KEY "your-api-key-here"')
    print("\nThen close and reopen VS Code/CMD and run the program again.")
    sys.exit(1)


# Create Gemini client
try:
    client = genai.Client(api_key=GEMINI_API_KEY)

except Exception as e:
    print("\nERROR while connecting to Gemini:")
    print(e)
    sys.exit(1)


# ============================================================
# GOOGLE BLOGGER LOGIN
# ============================================================

print("\nConnecting to Google Blogger...\n")

try:

    flow = InstalledAppFlow.from_client_secrets_file(
        "credentials.json",
        SCOPES
    )

    credentials = flow.run_local_server(port=0)

    blogger = build(
        "blogger",
        "v3",
        credentials=credentials
    )

    print("Successfully connected to Blogger!\n")

except FileNotFoundError:

    print("ERROR: credentials.json was not found.")
    print("Make sure credentials.json is in the same folder as this Python file.")
    sys.exit(1)

except Exception as e:

    print("ERROR while connecting to Blogger:")
    print(e)
    sys.exit(1)


# ============================================================
# FIND YOUR BLOG
# ============================================================

print("Finding your Blogger blogs...\n")

try:

    blogs = blogger.blogs().listByUser(
        userId="self"
    ).execute()

except Exception as e:

    print("ERROR while retrieving your Blogger blogs:")
    print(e)
    sys.exit(1)


blog_list = blogs.get("items", [])

if not blog_list:

    print("No Blogger blogs were found in this Google account.")
    sys.exit(1)


# ============================================================
# SELECT FIRST BLOG
# ============================================================

blog = blog_list[0]

BLOG_ID = blog["id"]

print("================================")
print("BLOG INFORMATION")
print("================================")
print("Blog name:", blog.get("name"))
print("Blog ID:", BLOG_ID)
print("Blog URL:", blog.get("url"))
print("================================\n")


# ============================================================
# GET ARTICLE TOPIC
# ============================================================

topic = input("Enter your article topic: ").strip()

if not topic:

    print("\nERROR: You did not enter a topic.")
    sys.exit(1)


print("\nTopic:", topic)
print("\nGenerating article with Gemini...")
print("Please wait. A long article can take a little while.\n")


# ============================================================
# GENERATE ARTICLE PROMPT
# ============================================================

prompt = f"""
You are an expert SEO content writer, researcher, editor, and Blogger HTML specialist.

Your job is to create a high-quality, original, helpful, people-first blog post suitable for publication on a professional Blogger website.

The article topic is:

{topic}

- Create an SEO-friendly title - Write a helpful introduction - Use clear H2 and H3 headings - Make the article detailed and useful - Use natural language - Avoid keyword stuffing - Include practical examples where appropriate - Include a conclusion - Do not mention that AI wrote the article - Return the article as clean HTML suitable for Blogger
"""


# ============================================================
# GENERATE ARTICLE WITH GEMINI
# ============================================================

try:

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            max_output_tokens=10000
        )
    )

    article_output = response.text.strip()

except Exception as e:

    print("\nERROR while generating the article with Gemini:")
    print(type(e).__name__ + ":", e)
    print("\nIf this is a timeout, first test with a shorter article or check your Gemini API quota/model access.")
    sys.exit(1)


# ============================================================
# CHECK ARTICLE OUTPUT
# ============================================================

if not article_output:

    print("\nERROR: Gemini returned an empty response.")
    sys.exit(1)


print("Article generated successfully!\n")


# ============================================================
# EXTRACT TITLE
# ============================================================

generated_title = topic

for line in article_output.splitlines():

    if line.strip().upper().startswith("TITLE:"):

        generated_title = line.split(":", 1)[1].strip()
        break


# ============================================================
# REMOVE METADATA FROM BLOGGER CONTENT
# ============================================================

html_start = article_output.find("HTML ARTICLE:")

if html_start != -1:

    article_html = article_output[
        html_start + len("HTML ARTICLE:"):
    ].strip()

else:

    article_html = article_output


# ============================================================
# CREATE BLOGGER DRAFT
# ============================================================

print("Creating Blogger draft...\n")

post = {
    "kind": "blogger#post",
    "title": generated_title,
    "content": article_html
}


try:

    result = blogger.posts().insert(
        blogId=BLOG_ID,
        body=post,
        isDraft=True
    ).execute()

except Exception as e:

    print("ERROR while creating Blogger draft:")
    print(e)
    sys.exit(1)


# ============================================================
# SUCCESS
# ============================================================

print("\n================================")
print("DRAFT CREATED SUCCESSFULLY!")
print("================================")

print("Title:", result.get("title"))
print("Post ID:", result.get("id"))

print("\nYour article has been saved as a Blogger draft.")
print("Open Blogger and check your Drafts.")

