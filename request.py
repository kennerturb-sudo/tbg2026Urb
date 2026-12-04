import urllib.request

try:
    with urllib.request.urlopen("https://api.example.com/data") as response:
        if response.status == 200:
            with open("data.json", "w", encoding="utf-8") as file:
                file.write(response.read().decode("utf-8"))
except urllib.error.URLError as error:
    print(f"Request failed: {error}")

print("Done")