from flask import Flask, render_template, request, jsonify
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import socket
import ipaddress

app = Flask(__name__)

def analyze(url):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)
    if not parsed.hostname:
        raise ValueError("Invalid URL")

    addresses = socket.getaddrinfo(parsed.hostname, None)
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global:
            raise ValueError("Invalid public address")

    response = requests.get(
        url, timeout=12,
        headers={"User-Agent": "SEOVision/1.0"}
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.title.get_text(strip=True) if soup.title else ""
    desc = soup.find("meta", attrs={"name": "description"})
    description = desc.get("content", "") if desc else ""

    headings = {
        f"H{i}": len(soup.find_all(f"h{i}"))
        for i in range(1, 7)
    }

    images = soup.find_all("img")
    missing_alt = sum(
        1 for img in images
        if not img.get("alt", "").strip()
    )

    checks = [
        bool(title),
        bool(description),
        headings["H1"] == 1,
        missing_alt == 0,
        response.url.startswith("https://")
    ]

    return {
        "url": response.url,
        "score": round(sum(checks) / 5 * 100),
        "title": title,
        "description": description,
        "headings": headings,
        "images": len(images),
        "missing_alt": missing_alt,
        "internal_links": len(soup.find_all("a", href=True)),
        "checks": checks
    }

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze_site():
    try:
        data = request.get_json()
        result = analyze(data.get("url", ""))
        return jsonify({"ok": True, "result": result})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400

if __name__ == "__main__":
    app.run()
