"""Read only anonymous calendar cell colours. No tokens or account sessions."""
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


class Graph(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a and "data-level" in a:
            key = date.fromisoformat(a["data-date"])
            level = int(a["data-level"])
            if 0 <= level <= 4:
                self.days[key] = level


def calendar():
    url = "https://github.com/users/popalon/contributions"
    graph = Graph()
    with urlopen(Request(url, headers={"User-Agent": "popalon-public-calendar"}), timeout=30) as response:
        if response.url.split("?")[0] != url:
            raise ValueError("Unexpected calendar redirect")
        graph.feed(response.read(2_000_000).decode("utf-8"))
    today = datetime.now(timezone.utc).date()
    end = max(graph.days)
    if abs((today - end).days) > 1:
        raise ValueError("Stale public graph")
    start = end - timedelta(days=140 + (end.weekday() + 1) % 7)
    levels = "".join(str(graph.days[start + timedelta(days=n)]) for n in range((end-start).days+1))
    return start, levels


def draw(start, levels, dark):
    palette = (["#212830", "#0e4429", "#006d32", "#26a641", "#39d353"] if dark else
               ["#e9edf1", "#9be9a8", "#40c463", "#30a14e", "#216e39"])
    cells, route = [], [(0, 2)]

    def move(x, y):
        a, b = route[-1]
        while a != x:
            a += 1 if x > a else -1
            route.append((a, b))
        while b != y:
            b += 1 if y > b else -1
            route.append((a, b))

    for n, value in enumerate(levels):
        x, y = divmod(n, 7)
        cells.append(f'<rect x="{14*x+1}" y="{14*y+1}" width="11" height="11" rx="2.4" fill="{palette[int(value)]}"/>')
        if value != "0":
            move(x, y)
    move(20, 0)
    move(0, 0)
    move(0, 2)
    route.pop()
    styles, snake = [], []
    colours = ["#2563eb", "#3986ee", "#58a4f5", "#82bafa", "#a4ccff"]
    for i in reversed(range(5)):
        positions = route[-i:] + route[:-i]
        a, b = positions[15]
        frames = "".join(f"{100*j/len(route):.3f}%{{transform:translate({x*14}px,{y*14}px)}}" for j, (x, y) in enumerate(positions + positions[:1]))
        styles.append(f"@keyframes s{i}{{{frames}}}.s{i}{{animation:s{i} 12s linear infinite}}")
        eyes = '' if i else '<circle cx="7.5" cy="4.5" r="1" fill="white"/><circle cx="7.5" cy="8" r="1" fill="white"/>'
        snake.append(f'<g class="s{i}" transform="translate({a*14} {b*14})"><rect x="1" y="1" width="11" height="11" rx="4" fill="{colours[i]}"/>{eyes}</g>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="294" height="98" viewBox="0 0 294 98">'
            f'<title>popalon · GitHub · 21 weeks from {start}</title>'
            '<style>@media (prefers-reduced-motion:no-preference){' + "".join(styles) +
            '}</style>' + "".join(cells + snake) + '</svg>')


if __name__ == "__main__":
    start, levels = calendar()
    print("PUBLIC_CELLS", start, levels)
    for theme in ("light", "dark"):
        Path(f"activity-{theme}.svg").write_text(draw(start, levels, theme == "dark"), encoding="utf-8")
