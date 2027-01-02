# post.hopperlace.tech

Website for Post from Another Time: home, privacy policy and support pages. Plain HTML and CSS, no build step, served by GitHub Pages.

Check `privacy.html` whenever the app starts storing or sending something new.

## The cards

The app reads `cards.json` for its cards and their order, and shows the next one each day at midnight UTC. Pictures are in `cards/`.

- Only add to the end of `order`. Moving or removing a card shifts everyone's calendar.
- `anchor` is the day of the first card. On launch day, set it and turn on `LAUNCHED` in `tools/check_cards.py`. Until then, cards and dates can change freely.
- Stories say only what the Library of Congress record or essays say, or what is plain to see in the picture. When in doubt, leave it out.
- GitHub checks every change (`tools/check_cards.py`), and after launch, opens an issue when fewer than 30 days of cards are left.
- The Library's catalogue, the stories and the picture trimming live on the `collector` branch.

## Sending a card

`/c/<id>/#1<message>e` opens a card someone has written. The message, names, stamp and date are packed into the part after `#`, which browsers don't send to the website, so there is nothing stored and nothing for us to see. Anyone who has the link can read the card.

- `c/card.js` packs and opens messages, `c/card.css` draws the card.
- `tools/make_send_pages.py` makes each card's page and its chat preview picture. Run it after adding cards (the check fails if a page is missing).
- The format starts with a version number. Links people have already sent must keep working, so add a new version instead of changing this one.
