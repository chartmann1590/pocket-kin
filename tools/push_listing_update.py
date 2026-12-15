#!/usr/bin/env python3
"""Replace Pocket Kin's store listing text (all languages) and the icon, feature
graphic and phone screenshots with the calmer teen-and-up set in
release/listing-2026-12-15/. Tablet screenshots are removed; Wear screenshots are
left untouched. The edit is committed with changesNotSentForReview=True, so it
waits in Publishing overview until someone sends it for review.
Reads the service account JSON from PLAY_SERVICE_ACCOUNT_JSON."""
import json, os, sys
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

PKG = "com.pocketkin.game"
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "release", "listing-2026-12-15")

def main():
    info = json.loads(os.environ["PLAY_SERVICE_ACCOUNT_JSON"].lstrip("\ufeff"))
    creds = service_account.Credentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    s = build("androidpublisher", "v3", credentials=creds, cache_discovery=False)
    listings = json.load(open(os.path.join(D, "listings.json"), encoding="utf-8"))
    eid = s.edits().insert(packageName=PKG, body={}).execute()["id"]
    try:
        current = {l["language"] for l in s.edits().listings().list(packageName=PKG, editId=eid).execute().get("listings", [])}
        print("Languages on Play:", sorted(current))
        missing = set(listings) - current
        if missing: print("Note: new languages added:", sorted(missing))
        for lang, body in listings.items():
            s.edits().listings().update(packageName=PKG, editId=eid, language=lang, body=dict(language=lang, **body)).execute()
            print(f"[{lang}] text updated: {body['title']}")
        for lang in sorted(current | set(listings)):
            for t in ["icon", "featureGraphic", "phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots"]:
                have = s.edits().images().list(packageName=PKG, editId=eid, language=lang, imageType=t).execute().get("images", [])
                if have or lang == "en-US":
                    s.edits().images().deleteall(packageName=PKG, editId=eid, language=lang, imageType=t).execute()
                    if t == "icon":
                        files = ["icon-512.png"]
                    elif t == "featureGraphic":
                        files = ["feature-graphic-1024x500.png"]
                    elif t == "phoneScreenshots":
                        files = ["phone-1.png", "phone-2.png", "phone-3.png"]
                    else:
                        files = []
                    for f in files:
                        s.edits().images().upload(packageName=PKG, editId=eid, language=lang, imageType=t,
                                                  media_body=MediaFileUpload(os.path.join(D, f), mimetype="image/png")).execute()
                    print(f"[{lang}] {t}: had {len(have)}, now {len(files)}")
        s.edits().validate(packageName=PKG, editId=eid, changesNotSentForReview=True).execute()
        r = s.edits().commit(packageName=PKG, editId=eid, changesNotSentForReview=True).execute()
        print("Committed edit", r.get("id"), "(not sent for review)")
    except Exception as e:
        print("ERROR:", e)
        try: s.edits().delete(packageName=PKG, editId=eid).execute()
        except Exception: pass
        sys.exit(1)

if __name__ == "__main__":
    main()
