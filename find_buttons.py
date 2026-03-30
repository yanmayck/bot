import codecs
from bs4 import BeautifulSoup

def find_buttons():
    try:
        with codecs.open("codigo_atividade_final.html", "r", "utf-8") as f:
            html = f.read()
            soup = BeautifulSoup(html, "html.parser")
            buttons = soup.find_all("button")
            for b in buttons:
                text = b.text.strip().replace("\n", "").replace(" ", "")
                if text:
                    print(f"Button text: {text}")
                    print(f"Class: {b.get('class')}")
                    print(f"Id: {b.get('id')}")
                    print("---")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    find_buttons()
