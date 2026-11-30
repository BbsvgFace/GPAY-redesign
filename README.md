# Google Pay redesign: case study

Portfolio case study for a **Google Pay redesign**, a course project for Human Computer Interaction (CS798H) by Bhargav Ram, Rakshith Venkatesh, Ravi Bhushan and Rupabrata Bhattacharya. It will live on [bhargavramch.com](https://bhargavramch.com).

## What's here

| Folder | Contents |
| --- | --- |
| `site/` | The case study page: `index.html` plus `a/` (images). Open `site/index.html` in a browser. This is the source to edit. |
| `source/` | Original inputs: the information architecture (`IA.pdf`) and mind map (`Mindmap.pdf`) exported from Figma. |

## Page structure

Four parts, each opening with a coloured band (blue, red, yellow, green):

1. **Understanding the challenge**: problem scenario, brief, research objectives, Double Diamond (click a phase)
2. **Learning from people**: review wall linked to the thematic analysis, survey charts (auto-rotate), personas, heuristic evaluation (sorted by severity), impact / frequency matrix linked to the feature priority list
3. **Designing it**: similar apps, SCAMPER (auto-advances), team photo, interactive mind map, sketch-to-screen gallery, zoomable IA (boxes open screens in the prototype), zoomable user flow, iterations, redesign carousel, coded prototype
4. **Did it work?**: method, tasks, old vs redesign timings, per-participant sessions, cognitive walkthrough, learnings

## Notes

- Type and sizing follow the Hold Up and Teerth Saathi case studies (Figtree, 880px reading column, 1120px breakouts). Google Sans Flex is used for the logo and inside the phone.
- Colours are the Google brand palette from the branding board, one colour per part.
- The interactive prototype is coded in HTML/CSS/JS from the final Figma screens (not screenshots). Eight tasks; a "Bank server busy" switch drives the failed-payment, record-as-debt and merchant flows.
- Everything is in one `index.html` with no build step and no external scripts; only Google Fonts load from outside.
- Source content comes from the Figma files *Gpay* (Final Presentation and Prototype/Final Screens pages), *GPAY PRESENTATION* and the *Gpay IA* board.

## Framer

`framer/GpayCaseStudy.tsx` is the same page as a Framer code component, used on bhargavramch.com/a-look-at-gpay. It is generated from `site/index.html`:

```
python3 tools/build_framer.py
```

The script scopes the CSS to `.gpc-in`, turns width media queries into container queries, leaves out the page's own nav and footer (the Framer ones take over), and points images at copies uploaded to Framer (`tools/framer_assets.json`). Re-upload any new or changed image and add it to that map before rebuilding.
