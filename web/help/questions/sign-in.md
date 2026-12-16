---
id: sign-in
question: Why do I have to sign in with Hugging Face, and what does the app get from my account?
topic: Using the app
also: login; hugging face account; allowed list; not on the list; e-mail address; sign out; cookie; open in its own tab
keywords: sign in; login; Hugging Face; e-mail; list; cookie; account
status: draft
see: data-sent, design-file
---
Only the hosted version asks for a sign-in, because a job uses a GPU and the Biohub credits of the person who runs the app. Learn, Tutorial, Examples and Help are open to everybody.

- **What the app gets:** your Hugging Face user name, your name and your e-mail address (the app asks for the `email` permission). It does not get your password and it does not get an access token that it keeps.
- **What it does with them:** it checks them against a list kept by the person who runs the app; it writes them into the record of each job you start and into the design files you download; the page shows your user name at the top.
- **Not on the list:** you are told so and nothing else happens. Send the e-mail address of your Hugging Face account (or your user name) to the person who runs the app. An e-mail address counts only when Hugging Face says it is verified.
- **How long:** the sign-in lasts eight hours, in a cookie of this app; "Sign out" removes it.
- **If the app is shown inside the Hugging Face website** (the page `huggingface.co/spaces/...` shows the app in a frame), your browser does not keep the cookie that the sign-in needs, so the sign-in cannot finish there and ends with "The sign-in attempt is not known any more". The sign-in card and the top bar then offer a link, "Open the app in its own tab"; the new tab goes to Hugging Face by itself and comes back to the page you were on.
