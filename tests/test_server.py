from sema.config import Config
from sema.server import make_app


class StubEngine:
    def __init__(self, cfg):
        self.config = cfg
        self.calls = []

    def speak(self, text="", **kw):
        self.calls.append(("speak", text, kw))

    def toggle(self):
        self.calls.append(("toggle",))

    def status(self):
        return {"state": "idle"}

    pause = resume = stop = toggle

    def skip(self, d):
        self.calls.append(("skip", d))


async def test_bridge_requires_token_and_extension_origin(aiohttp_client, tmp_path):
    cfg = Config(tmp_path / "c.json")
    eng = StubEngine(cfg)
    client = await aiohttp_client(make_app(eng))
    tok = cfg["server"]["token"]
    assert (await client.get("/ping")).status == 200
    assert (await client.post("/speak", json={"text": "hi"})).status == 401
    r = await client.post("/speak", json={"text": "hi"}, headers={"X-Sema-Token": tok, "Origin": "https://evil.example"})
    assert r.status == 401
    r = await client.post("/speak", json={"segments": [{"id": "a", "text": "Hello."}, {"id": "b", "text": " "}]},
                          headers={"X-Sema-Token": tok, "Origin": "chrome-extension://abc"})
    assert r.status == 200
    assert eng.calls[0][2]["segments"] == [{"id": "a", "text": "Hello.", "pause_after_ms": 0}]
    r = await client.post("/control", json={"action": "next"}, headers={"X-Sema-Token": tok})
    assert r.status == 200 and eng.calls[-1] == ("skip", 1)


async def test_learn_endpoint(aiohttp_client, tmp_path):
    cfg = Config(tmp_path / "c.json")
    client = await aiohttp_client(make_app(StubEngine(cfg)))
    tok = cfg["server"]["token"]
    assert (await client.post("/learn/analyze", json={"text": "hola"})).status == 401
    r = await client.post("/learn/analyze", json={"text": "La nación y la universidad."}, headers={"X-Sema-Token": tok})
    data = await r.json()
    assert r.status == 200 and data["lang"] == "es" and data["baseline"]["bridge"] == "es"
    assert any(t["other"] == "nation" for t in data["tokens"])


async def test_learn_page_and_data(aiohttp_client, tmp_path):
    from sema import server
    cfg = Config(tmp_path / "c.json")
    client = await aiohttp_client(make_app(StubEngine(cfg)))
    tok = cfg["server"]["token"]
    page = await client.get("/learn")
    assert page.status == 200 and "Sema · Learn" in await page.text()
    assert (await client.get("/learn/data")).status == 401
    server.LEARN_INBOX["text"] = "La nación."
    port = client.server.port
    r = await client.get("/learn/data", headers={"X-Sema-Token": tok, "Origin": f"http://127.0.0.1:{port}"})
    data = await r.json()
    assert r.status == 200 and data["inbox"] == "La nación." and server.LEARN_INBOX["text"] == ""
    assert {l["family"] for l in data["lessons"]} >= {"nouns", "verbs", "false"}
    assert data["links"]["ia-y"]["f-ph"] >= 1 and data["baseline"]["en"]["bridge"] == "en"
    r = await client.post("/learn/profile", json={"known": "en"}, headers={"X-Sema-Token": tok})
    assert (await r.json())["target"] == "es"
