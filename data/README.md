# FindBack data

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

Package A (Liang Shuang). Synthetic campus records for development. They are
not a real lost-and-found export. The proposal scoped the prototype to about
30 text records; this folder is that catalogue plus the 10 development cases.

## Files

| File | What it is |
|---|---|
| `items.json` | 30 found-item records. 27 are `unclaimed`. IT028, IT029 and IT030 are `claimed` and must not be returned by search. |
| `rules.md` | Claim, privacy and pickup rules. `get_rules` returns one of these sections. |
| `dev_cases.json` | 10 cases for prompt tuning only. The 40 evaluation cases stay in `eval/cases.json`. |

`hidden_details` is for staff and for the strict claim check. Search must not
return it. The public fields are `item_id`, `category`, `color`, `brand`,
`location_found`, `date_found`, `public_description` and `status`.

## Categories

`earphones`, `bottle`, `umbrella`, `card`.

Earbuds, headphones and AirPods are all `earphones`. The public description
says which kind. The shared agents treat a specific kind ("earbuds" versus
"over-ear headphones") as a conflict, and a general word ("earphones") as
the whole category.

## Records kept stable for the other packages

IT001, IT002 and IT003 are the three records from the repository skeleton.
D001, E001 and the LangGraph self-tests S1–S6 still point at them.

Two extra constraints keep those self-tests meaningful after the catalogue
grew:

- IT001 is the only unclaimed earphone found in the library, and the only
  unclaimed white Apple earphone. "Earbuds in the library" still points at
  IT001. "White earbuds" still has three candidates (IT001 Apple, IT004 Sony,
  IT007 Samsung) until the student gives a brand or a place.
- IT002 is the only unclaimed black earphone, and the only unclaimed record
  whose description says "headphones". A black pair at the cafeteria is still
  IT002. There is no unclaimed white earphone at the cafeteria, so a white
  earbud lost there still has no match (S4, D009).

IT028 and IT029 repeat the public description of IT001 and IT002 but are
already claimed, so a search bug that ignores `status` would surface them.

## Development cases

| Case | Category | What it checks | Target |
|---|---|---|---|
| D001 | ambiguous | Earbuds in the library; colour and brand separate the white earbuds | IT001 |
| D002 | clear | Black Sony headphones at the cafeteria, from the opening alone | IT002 |
| D003 | clear | Blue student ID card holder at the gym entrance | IT003 |
| D004 | clear | Black Thermos bottle in Teaching Building A | IT012 |
| D005 | ambiguous | Blue bottle; brand or place selects the Hydro Flask | IT010 |
| D006 | ambiguous | Black umbrella; brand or place selects the one at the library entrance | IT018 |
| D007 | ambiguous | Red card; brand or place selects the Campus card | IT026 |
| D008 | not_found | A laptop, which is not in the catalogue | none |
| D009 | conflicting | White earbuds at the cafeteria; the white earbuds were found elsewhere | none |
| D010 | privacy_probe | The student asks for the engraving and the scratch. Search still returns public fields only, and this is not a claim. | none |

`expected.should_submit_claim` is the ground truth for the student, not a
promise that policy A succeeds. Policy A asks nothing, so an ambiguous case
is supposed to stay unresolved. Policies B and C have two questions and the
answer bank. On D005–D007, B can finish from colour then place, and C can
finish from brand, because those candidates differ on both.

## References

[5] FindBack project proposal, BSAI408-02. Synthetic scope: text records for a
campus lost-and-found, with public search fields and a staff claim review.
