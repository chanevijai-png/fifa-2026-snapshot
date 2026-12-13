import streamlit as st

import ui

ui.page_header("Thank you", "Credits", "Where the data, photos, flags and fonts in this app come from.")

st.subheader("Data")
st.markdown(
    "- Match reports: FIFA Training Centre post-match reports.\n"
    "- Open dataset: [Worldcup26 by Alamyy](https://github.com/Alamyy/Worldcup26), licensed "
    "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cleaned and reshaped for this app.\n"
    "- This is a fan project. It is not affiliated with or endorsed by FIFA."
)

st.subheader("Flags and fonts")
st.markdown(
    "- Flags: [flag-icons](https://github.com/lipis/flag-icons) by Panayiotis Lipiridis, MIT licence.\n"
    "- Fonts: [Space Grotesk](https://github.com/floriankarsten/space-grotesk) and "
    "[Inter](https://github.com/rsms/inter), SIL Open Font License 1.1.\n"
    "- Licence texts are in the `static/licenses` folder."
)

credits = ui.all_credits()
for kind, label in [("stadiums", "Stadium photos"), ("players", "Player photos")]:
    st.subheader(label)
    items = credits[kind]
    if not items:
        st.caption("None downloaded yet.")
        continue
    st.caption(
        "All from Wikimedia Commons under free licences. Images were resized for this app; "
        "click a title to see the original and its full licence."
    )
    rows = []
    for key, c in sorted(items.items()):
        title = c["title"].replace("File:", "")
        lic = f"[{c['license']}]({c['license_url']})" if c.get("license_url") else c["license"]
        author = (c.get("author") or "Unknown").replace("|", "/").replace("\n", " ")
        rows.append(f"| [{title}]({c['source']}) | {author} | {lic} |")
    st.markdown("| Photo | Author | Licence |\n|---|---|---|\n" + "\n".join(rows))

ui.footer()
