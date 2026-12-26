import streamlit as st

from ui import state

st.title("Your key and data")
if state.PUBLIC:
    st.warning("This is a shared copy of the app, so your key passes through its server while a test runs. If you would rather not, "
               "run the app on your own computer: it is free and takes a few minutes.")
st.markdown(f"""
**Your key**
- It stays in this app's memory while the tab is open. It is not written to a file, a log or the database.
- It goes only to the company you chose. garak never sees it: garak gets a one-time password for the local gateway.
- When a test ends, the gateway forgets it.
- Use a new key with a small spending limit, and delete it when you are done.

**Your results**
- {"They are kept in memory for this visit only. Download what you want to keep." if state.PUBLIC else "They are saved on this computer, in `data/crashlab.db`. Delete any test on the Results page."}
- The attacks and your pasted app instructions are sent to the model you test, so do not paste real secrets.

**What goes online**
- Requests go to the model you chose. A model on your own computer needs no internet.
- Two crash tests download public data from Hugging Face the first time.

**Use it fairly**
- Test only models and apps you own or have permission to test. Some companies limit automated attacks in their terms, so check first.
""")
