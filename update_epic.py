import json, re, urllib.request
from datetime import datetime, timezone
url="https://store-site-backend-static-ipv4.ak.epicgames.com/freeGamesPromotions?locale=en-US&country=CA&allowCountries=CA"
req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
data=json.load(urllib.request.urlopen(req,timeout=30))
now=datetime.now(timezone.utc)
game=None
for e in data["data"]["Catalog"]["searchStore"]["elements"]:
    promos=(e.get("promotions") or {}).get("promotionalOffers") or []
    if promos and promos[0].get("promotionalOffers"):
        o=promos[0]["promotionalOffers"][0]
        start=datetime.fromisoformat(o["startDate"].replace("Z","+00:00"))
        end=datetime.fromisoformat(o["endDate"].replace("Z","+00:00"))
        if start<=now<end:
            img=""
            for k in e.get("keyImages",[]):
                if k["type"] in ("OfferImageWide","DieselStoreFrontWide"):
                    img=k["url"];break
            if not img and e.get("keyImages"): img=e["keyImages"][0]["url"]
            game=(e["title"],img,end)
            break
if not game: raise SystemExit("no free game found")
title,img,end=game
end_str=end.strftime("%b %d, %H:%M UTC")
html=open("index.html").read()
html=re.sub(r"<p style=\"margin:8px 0 0 0;color:#f2f0e9;font-size:34px\">[^<]+</p>", "<p style=\"margin:8px 0 0 0;color:#f2f0e9;font-size:34px\">"+title+"</p>", html)
html=re.sub(r"https://cdn1\.epicgames\.com/[^'\"]+", img, html)
html=re.sub(r"Claim before [^<']+", "Claim before "+end_str, html)
open("index.html","w").write(html)
print(title,end_str)
