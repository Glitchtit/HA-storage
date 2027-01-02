## 0.31.22

- Stock: using up the opened half of a pack, by hand or by cooking, no longer leaves the next sealed pack marked opened
- History and the Dashboard round amounts like the stock page, instead of showing numbers such as 0.06666666666666667
- Voice and Home Assistant's to-do list no longer add a retired generic item; they look for an active product instead
- Units and Groups show why Storage refused a change instead of a fixed "failed" message; a new unit needs an abbreviation
- Recipes: "ps" (pussi) and "ruokalusikallista"/"teelusikallista" are read as units, so those lines no longer arrive as pieces needing review

## 0.31.21

- Locations and the shopping list show why Storage refused a change, e.g. a location name that is already taken, instead of a fixed "failed" message

## 0.31.20

- Backups: Home Assistant now stops Storage briefly while it backs it up and starts it again afterwards, so the database in a backup is always complete. Stock, Recipe, Scraper and Print cannot reach Storage during that time.

## 0.31.19

- Recipes: editing a recipe's shopping row to another unit (4 dl to 400 ml) no longer makes the next push for more servings add the wrong amount; a top-up on a package row rounds up to whole packages
- Shopping list: undoing a purchase puts a recipe row back with each recipe's share, so pushing one of its recipes again for more servings tops it up instead of adding nothing
- The product editor shows why Storage refused a save, e.g. a parent that would form a loop, instead of "Could not save changes"
- Using part of a pack by hand, by voice or from the Stock app marks that pack opened, the same as cooking does

## 0.31.18

- Recipes: a recipe name with a comma no longer doubles amounts on the shopping list or stops another recipe from being added
- Recipes: sending a recipe again for more servings tops its shopping rows up to the new amount, instead of adding nothing
- Settings: the Gemini and Claude API keys are hidden on the add-on's settings page

## 0.31.17

- Recipes: cooking or adding to the shopping list with 0 servings is refused, instead of using the whole recipe
- Recipes: adding a recipe whose name has a comma to the shopping list twice no longer repeats its name and amount in the row

## 0.31.16

- Receipts: a refund line (amount 0 or less) is reported as an error for that line instead of adding negative stock; the other lines still go in
- Receipts: a comma number, an odd line or a missing store name from the AI no longer throws away the whole receipt photo
- Optimize and Fix expiry say "AI is not set up" straight away when no AI provider and key are set, instead of saying they started and then failing
- Reading a receipt without Claude says what to set ("set ai_provider to claude and claude_api_key"), and a refused Claude key is reported as a setup problem, not as a failed read

## 0.31.15

- Cooking a recipe updates the minimum-stock rows on the shopping list right away, not up to 5 minutes later
- Food marked as spoiled from Home Assistant or the Stock app is filed under its location in Insights, not under "Unknown"
- Adding stock or a shopping item with an amount of 0 or less is refused, instead of lowering the total for good
- History: the From and To dates are your local days, not UTC days
- Dashboard and Insights count days left the same way as the Stock tab, also around the October clock change
- Deleting a product warns that its purchase and waste history goes too, and suggests unticking Active instead
- Integration 0.6.30: adding to the shopping list with an amount of 0 or less is refused

## 0.31.14

- Shopping list: an item added from Home Assistant no longer merges into a row kept in grams, kilograms or litres (500 g flour stays 500 g, with a separate row for the Home Assistant add)

## 0.31.13

- Two phones using the same item at once no longer lose one of the changes: consume, open, move and spoil each finish before the next one reads the stock
- Shopping list: an item added from the web and the same item added from Home Assistant merge into one row
- Shopping list: a minimum-stock row of something kept in packs or pieces asks for whole packs (2, not 1,5)
- Moving stock to the location it is already in is refused, so undo keeps working
- Food thrown away as spoiled is valued at what was paid for it, not only at the product's price
- A ticked minimum-stock row that is never cleared is removed on restock, so the item comes back on the list next time it runs low
- Integration 0.6.29: the Barcode Queue sensor counts only barcodes still waiting, not every one ever scanned

## 0.31.12

- Shopping list: changing the amount or unit of a minimum-stock row keeps your value; the row becomes yours and sync no longer resets it to the deficit (e.g. 500 g stepped to packs came back as 500 packs)
- Deleting a product group that products still use is refused with a message naming how many use it, instead of silently clearing their group
- Integration 0.6.28: `find_stock` rows give the unit and an amount rounded to 3 decimals, and lots in different units are listed separately

## 0.31.11

- Shopping list: amounts show rounded as "2,1 kg" instead of "2.0999999999999996 Kilogram"
- Integration 0.6.27: a slow or failed weekly digest no longer makes every Storage sensor unavailable

## 0.31.10

- Factory reset keeps the AI settings from the add-on options, so AI works right after a reset instead of only after a restart
- Emptying an AI key in the add-on options removes it, so Storage and the sister apps stop using it; an emptied Claude model uses the current default
- Food added from a receipt gets the local date and the product's shelf life, so a shelf life the AI sets later applies to it too
- Confirming shopping-trip matches no longer fails after saving, and still saves the brand links, when updating the shopping list fails
- Integration 0.6.26: the Low Stock sensor counts products that are out of stock, and no longer counts one sitting exactly at its minimum

## 0.31.9

- A consume, undo, lot delete, spoil or product edit that was saved no longer answers an error when updating the shopping list fails afterwards, so Assist no longer retries and consumes twice
- Adding a barcode another product already has says which product owns it, and Products shows barcode errors instead of doing nothing
- Shopping list: typing over a picked product no longer adds the earlier product
- Integration 0.6.25: Assist's yes/no check before consuming names the product instead of "product id 7"
- Integration 0.6.25: renaming a hand-typed item in HA's to-do card saves the new text; renaming a product item is refused with a reason instead of silently reverting
- Integration 0.6.25: `run_optimize` reports Storage's reason ("nothing missing", "already running") instead of a raw error
- Integration 0.6.24: the add-on is found through Home Assistant's own Supervisor client (the old way stops working in HA 2027.6)

## 0.31.8

- Leaving AI Optimize while it runs no longer loses the job: coming back shows the running job's log and keeps following it, or the last job's result, instead of an idle page whose Start answers "already running"
- Integration 0.6.23: while the add-on restarts or fails, stock sensors and the shopping to-do become unavailable and keep their last values instead of dropping to 0 and an empty list

## 0.31.7

- Factory reset wipes every table, so products created afterwards no longer inherit old history, aliases or bundles
- The "What's new" popup appears again after an update (the add-on image was built without the changelog)

## 0.31.6

- Emptying a product's best-before days no longer takes Products and Stock offline; setting name, unit, active, staple or minimum stock to empty answers 400 naming the field instead of a 500
- Adding a product to Storage's own shopping list keeps the product's unit (500 g was saved as 500 packages)
- Settings loads again: the Database and AI cards no longer hang on the removed Home Assistant shopping/stock list status calls, and those two dead cards are gone
- A recipe's stock column follows the server's status per ingredient (staples and lots of unknown amount no longer show ❌, "to taste" no longer shows ✅) and refreshes after a Match change
- The Stock dialog says when a transfer, open or consume did nothing or only part of it, instead of closing as if it worked
- Deleting a location that still holds stock answers 409 "move them first" instead of a 500, and the Locations page shows that message
- Merging a product asks for confirmation first
- Food on its best-before day shows "Today" on the Dashboard, not "Expired 0d ago"; Stock counts days by the local date, also between midnight and 02:00/03:00
- Dashboard recent purchases, product history and the Barcode Queue show local time instead of UTC
- History's Until date includes that day
- A recipe's "Add to shopping list" button says "Added N" or "Nothing missing" instead of always "Added!"
- Stock amounts show 0,1 instead of 0.09999999999999998
- "Top-level only" in Products works: it filters the list instead of being refused with a 422
- Integration 0.6.19: ticking or removing a shopping item in HA's to-do card reports a Storage error instead of silently reverting
- Integration 0.6.19: adding to the shopping list by voice reads out a Storage error instead of ending the assistant's reply

## 0.31.5

- Storage now also answers on its IPv6 address, so Stock, Recipes and Print stop logging "connect() failed (111: Connection refused)" for every API call (the calls were already working over IPv4)

## 0.31.4

- Security: axios updated in the app (lockfile only): 1.15.0 to 1.22.0, with form-data 4.0.6 and follow-redirects 1.16.3; `npm audit --omit=dev` is clean

## 0.31.3

- "Today" is the local date, not UTC: stock added between midnight and 02:00/03:00 gets today's purchase date and the right best-before, and the expired and use-soon lists no longer lag behind after midnight

## 0.31.2

- The end-of-trip match now clears the shopping-list row in the row's own unit: a 400 g row matched by one pack is cleared, not left at 399 g. A bought pack with a known size (1 kpl = 400 g) covers 400 g of a 600 g row, leaving 200 g

## 0.31.1

- Undoing a voice add now puts back the shopping-list rows the purchase ticked off, the same way swiping away a mis-scan in Stock does. The new `POST /api/stock/{stock_id}/undo-add` removes the lot, its purchase record and restores the list rows in one step; it is refused once some of the lot was used or if it was added more than an hour ago (`within_minutes`)
- Integration 0.6.16: `ha_storage.undo_add_stock` uses that endpoint and reports `put_back_on_shopping_list`. It needs add-on 0.31.1: update the add-on first

## 0.31.0

- A consume can be undone: `POST /api/stock/consume/undo` puts the latest consume (or spoil) of the last hour back exactly as it was, lots and best-before dates included, and removes it from the history. Consumes from before this version cannot be undone
- Integration 0.6.13: voice assistants can undo a consume ("no, I only took two" undoes and consumes the right amount) with the new `ha_storage.undo_consume` action; "only 3 left" consumes the amount in stock minus 3
- Integration 0.6.13: a consume while the add-on is down or restarting now tells the assistant so instead of breaking its reply, a consume before Storage is set up is an error instead of a silent success, and an amount of 0 is refused with a reason instead of "not in stock"
- Integration 0.6.13: when a voice assistant sends the same consume or add twice within 10 seconds, it is still done once, but the assistant is now told, so it can ask if you really meant two

## 0.30.1

- When the AI gives a product its storage location, only the stock that was sitting in the fallback location (because the product had none) moves there. Stock you put somewhere else yourself, by voice or by moving it, stays where it is. Stock you deliberately put in the fallback location (the first location) still moves

## 0.30.0

- New products are placed and filled in by one background queue. A newly scanned product now costs two AI calls instead of six, and several products scanned in a row share those two calls. A product the AI could not reach is tried again by itself within minutes
- The AI picks the aisle group and the storage location only from the ones that exist; it no longer invents product groups. Add a group on the Optimize page (or under Product groups) and it can be picked from then on. A catalog with no groups at all starts with the aisles the Stock app sorts by
- Values you set by hand are kept: change a product's group, location or best-before days yourself and neither Optimize nor the queue will overwrite it. (This starts now: values edited before this version are not known to be yours until you edit them again)
- Optimize has two modes: re-check everything, or "Only fill in what is missing", which looks only at products that lack a group, a location or best-before days
- Multi-packs are recognised from the name ("6x0,33l") instead of by the AI, and merged into the single-unit product only when a product with exactly that name exists
- New add-on option `house_rules`: tell the AI in your own words where your household keeps things. The built-in default still puts drinks in the fridge
- An optimize that hits an AI error stops and says why instead of skipping batches
- A store check that knows no price keeps the last known price of a product that is in stock, so prices no longer disappear after an availability sweep
- A generic item created by hand is connected like one created by a recipe import (placed, grouped, and matching products moved under it)
- Saving a product in Storage sends only the fields you changed, so it no longer puts back values that were filled in while the panel was open, and only those fields count as set by hand
- The best-before field of a new product can be left empty; the AI then fills it in (it used to save 0, "never expires")
- Buying a product that is not under a generic item yet gives the linker another try, as before
- Integration 0.6.10: the `ha_storage.run_optimize` action drops the "Fresh seed" option, which did nothing, and gains "Only fill in what is missing"
- A product the AI cannot answer for no longer holds up the products after it; a change you save while an optimize runs is kept; merging multi-packs keeps the stock value right

## 0.29.6

- AI answers are held to a fixed shape by the provider itself (Claude, Gemini and Ollama structured output) for product linking, generic-item upkeep, ingredient matching, the product search for generic items and the shopping-trip matching. Answers that used to be dropped because the JSON came back wrapped in prose or in the wrong shape no longer are. A model or server that does not support this is asked the old way
- An AI answer that was cut off at the output limit is reported as such instead of being asked for again three more times
- A warning is logged when the catalog has more generic items than fit in one AI prompt, since the ones left out can never be matched

## 0.29.5

- AI optimize no longer multiplies stock. A multi-pack with no single-unit product to merge into was renamed and its stock multiplied by the pack size, on every run after the scraper's Update put the store name back (one six-pack became 6, then 36). Such a pack now stays its own product; Storage already knows from the name how many pieces a pack holds
- A multi-pack merge that fails no longer undoes the location, shelf life and group that the same run had just given other products
- A "pack" of more than 24 (200 cotton swabs) is no longer merged into another product
- A wrong API key or a retired AI model stops an optimize at once and the log says why, instead of retrying every batch four times and finishing as "done"; rate limits wait as long as the provider asks
- New products always get their group, location and shelf life from Storage itself, also when they were placed under a generic item straight away. Stock 2.14.7 no longer asks for a second optimize, so a newly scanned product costs half the AI calls
- Default AI models are current ones: `gemini-3.6-flash` and `claude-haiku-5-5` (the old defaults were retired by their providers). A model you chose yourself is kept
- Optimize batch size is limited to 10–200 products per AI call; larger batches cut the answer off

## 0.29.4

- Stock added before a product had a storage place no longer stays in the wrong place (it landed in Bathroom): when AI optimize picks the product's place, its stock moves there too. With no place known, new stock now goes to the first place created (Fridge) every time instead of an arbitrary one

## 0.29.3

- Voice assistants can use the stock: "what is in the freezer?", "consume all the fries in the freezer". The integration (0.6.7) hands Assist a stock lookup and the consume action; verified on Home Assistant 2026.11
- Stock can be consumed from one location only, so "the bread in the freezer" no longer takes the older loaf from the pantry

## 0.29.2

- Using or moving stock by hand keeps the opened count right: using one of two opened items leaves one opened, the opened item is used first, and an opened pack moved to another place stays opened there. A product used up in small portions (tenths) now leaves the stock list instead of staying behind as "0 in stock"

## 0.29.1

- A preferred variant is never taken for the ingredient it refines: "cheddarraaste" (grated cheddar) no longer collapses into "Cheddar", so sliced cheddar stops counting as the grated cheddar a recipe asks for. A wrong match remembered by an earlier import is corrected on the next one

## 0.29.0

- Recipe ingredients can prefer a variant: "2 prk ruokakermaa Kolme juustoa" asks for the cheese-flavoured cream first, while plain ruokakerma still counts as a substitute. The recipe stays cookable with the substitute and says so, the shopping list asks for the preferred cream, and cooking uses it first
- Importing a recipe keeps flavour, form and preparation (Kolme juustoa, grated, honey-marinated, stock cube) as that preferred variant; brand names never count
- The admin recipe view cycles an ingredient through loose, prefer and strict

## 0.28.9

- Importing a recipe also tidies the ingredients it already knew: a product sitting one level too high ("Valio ruokakerma" directly under "Kerma") moves down to the ingredient the recipe asks for ("Ruokakerma"), so it counts as in stock
- Product matching tolerates Finnish word endings, so "Pirkka kanan fileesuikale hunajamarinoitu" is found for "Hunajamarinoidut broilerin fileesuikaleet"

## 0.28.8

- A new generic ingredient picks up the specific kinds you already have: importing a recipe that creates "Riisi" moves "Basmatiriisi" and "Jasmiiniriisi" under it, so the recipe sees that rice in stock. Only kinds a recipe could use in place of the plain ingredient move (porridge rice does not count as "Riisi"); unsure matches become link proposals. The concept sweep does the same for the whole catalog

## 0.28.7

- AI features (optimize, receipt scanning) work with newer Claude models (5.x), which think before answering: the answer text is read past the thinking block, and there is more output room so thinking doesn't cut the answer short

## 0.28.6

- English throughout: the suggested-links panel (Accept / Reject, Uncertain), purchase-rhythm hints ("every ~N d, bought M d ago (overdue)"), and the History time stamps
- Shopping rows added from a recipe say "From recipe: …"; existing "Reseptistä: …" notes are rewritten once at startup and still recognised

## 0.28.5

- Integration 0.6.5: setup finds the add-on through the Supervisor again (it asked for the wrong add-on name); the fallback address is now the add-on's own hostname instead of `homeassistant.local:8099`

## 0.28.4

- New icon and logo in the add-on store, part of one matching set across all GlitchyRee apps
- Integration 0.6.3: its own icon and logo on the Integrations page (Home Assistant 2026.3 or newer)

## 0.28.3

- Correcting a stock lot can also fix its amount, for example rolls that were counted as packs

## 0.28.2

- A stock lot can be corrected in place (PUT /api/stock/{id}): the product it belongs to, its unit, location or best-before date. A correction logs no purchase or use
- A store can be removed (DELETE /api/stores/{id}), together with what is known about its assortment
- The copy of retired unit conversions kept since 0.25.0 is dropped once at startup; the ingredient undo log stays

## 0.28.1

- The Gemini API key is sent in a request header instead of the URL, so a failed AI call no longer writes the key into the add-on log
- A recipe line counted in pieces ("1,5 perunaa", "4 maustepippuria") no longer tells you to buy that many bags or jars when the product is sold by weight or volume: without a piece weight the hint says to buy about one package

## 0.28.0

- A generic item on the shopping list now names a product to buy even when none of its products was bought before: one sold in your stores first, then one with a price, then the oldest
- A generic item on the open shopping list with no product at all gets one automatically: Storage searches K-Ruoka through the Scraper add-on, the AI picks the hit that is the item, and the Scraper creates it under the item with its picture, barcode and price. Each item is searched once; when K-Ruoka has nothing it is tried again a day later (three times in all), and while the Scraper or the AI is unavailable the search waits 15 minutes and no item is marked. It needs the Scraper add-on (2.6.0 or later) and an AI provider. `GET /api/shopping-list/find-products` lists the searches, `POST` starts one
- HA integration 0.6.2: the to-do list names the product to buy instead of the generic item

## 0.27.1

- Undoing a mis-scan (`/stock/correct-purchase`, HA-stock's swipe −1) puts back the shopping rows the scan took off the list, with their note, recipe and set; a row you removed by hand afterwards stays removed, and a ticked row, or one whose amount you switched to packages in the meantime, is left as it is. The answer lists them (`restored_rows`)
- HA integration 0.6.1: no more "Could not register Storage panel" warning at start. The integration no longer tries to add a sidebar panel of its own; the add-on's own "Storage" sidebar entry is the UI

## 0.27.0

- Each shopping row says what to buy: under a generic item, the product you buy most (last half year, else the last one bought), and how many packages cover the amount, marked approximate when estimated (`display.buy_product_id`, `buy_product_name`, `buy_count`, `approx`)
- Buying a product clears its own rows and the rows of the generic items above it, converted into each row's unit: a 2 kg flour bag covers "5 dl vehnäjauho", a 10-egg carton "6 kpl kananmuna". A row the purchase cannot be measured against counts as bought; a pinned item still waits for its exact product. `/stock/add` returns the rows it cleared (`cleared_rows`)
- Committing a receipt clears shopping rows and updates minimum-stock rows at once, like scanning
- `POST /api/shopping-list/apply-basket` re-applies scanned products that cleared nothing (they may have been sorted under a generic item since), so finishing a trip needs the AI match only for what is left
- `POST /api/shopping-list/{id}/swap` changes what to buy and keeps the row's amount, unit, recipe, set and note; a product under the row's generic item becomes its preferred product
- A row's amount can be set in packages (`PUT {amount, unit_id: null}`); zero or negative amounts are refused, and clearing a note no longer breaks the list
- `GET /api/recipes` counts each recipe's missing and partial ingredients (`missing_count`, `yellow_count`); `GET /api/recipes/suggest` lists recipes you can cook now, those using soon-expiring stock first, counting stock under each ingredient
- `GET /api/products/lookup?name=` finds what a spoken name means, aliases and generic items first
- Renaming a product renames its shopping rows
- Recipe import flags a line with an unknown unit word and no amount, and a known variant no longer creates its generic as a stray new concept
- Each request gets its own database connection: bursts of requests (HA-stock opening) no longer fail with "bad parameter or other API misuse", and a failed request cannot leave half of its writes behind
- A scan or receipt is never reported as failed because updating the shopping list afterwards failed (the purchase is saved; a retry would have bought it twice), and a failed 5-minute shopping sync no longer keeps other writes locked out until the next run
- HA integration 0.6.0: shopping-list items show their quantity ("Kerma 3,5 dl"), and adding by name asks Storage first, so "maito" adds the generic item

## 0.26.2

- Minimum-stock rows for concepts come only from Storage's own sync, which counts the stock of every product under the concept; an HA-stock tab that has not reloaded since 2.12.1 can no longer add them from the concept's own, empty stock
- The sync removes a duplicate automatic row left when two devices added the same item at once

## 0.26.1

- The 5-minute shopping-list sync no longer keeps the database's write lock after a run that changed nothing. Because of it, background jobs that write through their own connection (the concept sweep after upgrading, the follow-ups after a recipe import, linking a newly bought product) could fail with "database is locked"

## 0.26.0

- Recipe import now asks Storage which product each ingredient is (`POST /api/ingredients/resolve`): known words bind through their aliases, the rest through one AI match, and only a genuinely new ingredient becomes a new concept, so duplicate stubs stop appearing; requires HA-recipes 2.8.0
- Concepts are visible: they are active, sit in a real aisle group and carry a "Concept" marker in Products, where you can also filter by kind; the "Group master" group is retired
- Aliases: every spelling seen in recipes (Swedish, English, variants) binds to one concept; a concept's detail view lists its aliases and lets you add or remove one
- A new concept adopts the matching products you already have, moves under its broader concept, gets an aisle group and the density or piece weight its recipes need; this runs in the background when AI is configured, and once over the whole catalog after upgrading (`POST /api/concepts/sweep` runs it again)
- The reconcile sweep merges twin concepts (another spelling of the same name, or a sub-product with its parent's name) without losing recipe rows
- Recipe ingredients keep their source line and flag a line whose unit could not be read; `PUT /api/recipes/{id}/ingredients` replaces a recipe's ingredients in one step and keeps the old rows in a backup table
- Products created without a kind are products you buy; receipt scanning never suggests a concept; AI Optimize gives a concept an aisle group and nothing else; low-stock alerts on the dashboard count a concept's products
- Concepts now appear in product pickers and lists, so the product count (and the HA "Storage Products Total" sensor) grows by the number of concepts
- Upgrading turns concept-looking packs back into products (for example "Pepsi Max … 18-pack"), makes concepts visible and merges twin concepts once. To go back to 0.25.x, restore the backup taken before upgrading

## 0.25.0

- Recipe availability converts every unit properly and counts stock anywhere under an ingredient: a 2 kg flour bag counts as ~33 dl, a 10-egg carton as 10 eggs
- Partial stock now shows yellow with the amount you have instead of red; a small need from a big opened bag counts as available
- "Add to shopping list" (`POST /api/recipes/{id}/to-shopping`, now with `mode` and `servings`) puts each shortfall on the ingredient itself in recipe units, never on its parent category, merges needs from several recipes (and a product used twice in one recipe) and does not double rows when pressed again
- Cooking deducts from the products actually in stock under each ingredient, oldest first, and marks a partly used pack opened
- Products have a kind (concept or product you buy) and quantity facts (content per package, pieces per package, density, piece weight), editable in the product form; existing data is migrated automatically on first start and replaced conversion rows are kept in a backup table
- Shopping-list rows carry a display text with their unit (`display.qty_text`)
- Minimum stock set on a concept counts every product under it
- Deleting a product that a recipe or bundle uses is refused with a hint to merge; the new Merge action moves everything to another product
- AI Optimize no longer rewrites parent groupings, creates parent products or deletes recipe ingredients; it assigns aisle groups, locations and best-before days, merges genuine multi-packs, then links loose products under matching concepts
- Upgrading migrates product data once; replaced conversion rows are kept in the `unit_conversions_backup_qty1` table. To go back to 0.24.x, restore the backup taken before upgrading — downgrading the add-on alone leaves the old version without those rows

## 0.24.3

- Integration 0.5.5: when a spoken shopping item matches several products, the voice/AI assistant now picks the most plausible one itself (bought before, else the plain everyday version) and says which it added, instead of asking you to be more specific

## 0.24.2

- Integration 0.5.4: no more "Detected blocking call to load_verify_locations" warnings at Home Assistant startup. HTTP clients now reuse Home Assistant's pre-built SSL context instead of loading the certificate bundle inside the event loop
- Voice/AI shopping adds: a single product name that only contains the spoken word mid-word ("egg" inside "Reggiano") is no longer added automatically; it is offered as a possible match instead
- Unresolved names tell the assistant to retry with the Finnish word (eggs = kananmuna, milk = maito, ...); when several products match it offers them as choices, listing ones the household has bought first, and picks the one bought before if exactly one was

## 0.24.1

- Integration 0.5.3: the Storage Shopping List todo entity supports adding items again, so the Home Assistant voice/AI assistant can add to it ("add X to the storage shopping list"). The item text is resolved to an existing Storage product (exact, then substring match); an ambiguous or unknown name now returns a readable error the assistant can relay (and an HTTP 400 with the message over the REST API) instead of a generic "Error handling HassListAddItem"
- When a spoken name doesn't resolve (e.g. "milk" vs Finnish product names), the error also lists the household's most frequently bought products from the past year, so the assistant can add the usual one (e.g. the usual milk) on its own and say which it picked

## 0.24.0

- New quick-add shopping bundles API (`/api/bundles`): named sets of products ("Taco night") that can be pushed onto the shopping list in one tap; pushes skip products already on the list, and shopping rows remember their source bundle (`bundle_id`)
- Plain manual shopping adds no longer merge into bundle-attributed rows

## 0.23.1

- Expiry rebase now also catches stock lots still carrying the historic 60-day creation default under products whose best-before default was changed by an earlier optimize run (previously only lots matching the current default were rebased, so pre-existing 60-day lots kept their bogus dates)

## 0.23.0

- AI expiry logic overhauled: non-perishable household goods (toilet paper, laundry detergent, cleaning agents, tampons, baking paper, candles, etc.) now get best_before_days = 0 = "does not expire", and shelf-stable foods get realistic long estimates (condiments 540d, dry pasta 1095d, canned 1095d, ...) instead of inheriting the 60-day default
- When the AI changes a product's best-before default, existing stock lots that inherited the old default are rebased to the new date (manual per-lot overrides stay untouched); 0 clears the lot date so the item leaves the expiring/expired panel
- New POST /api/ai/fix-expiry background task: fixes best-before defaults and lot dates across all active/stocked products without touching categories, parents, locations, or pack structure; poll via GET /api/ai/optimize/{task_id}
- AI best-before values are sanity-clamped (negative = ignored, capped at 10 years)

## 0.22.1

- Store rows in product details are now clickable: the ✓/✕ badge toggles carries / does not carry (recorded as a manual override; a later scraper check of that store wins again)
- POST /api/products/{id}/stores accepts an optional available flag for explicit "does not carry" entries
- Manual store rows now use 🗑️ for remove, so it isn't confused with the ✕ not-carried badge

## 0.22.0

- Product details now show per-store availability: which mapped stores carry the product, with price and last-checked date
- Stores can be added manually to a product ("I know this store carries it") — pick a known store or type a new name; manual rows are labeled and removable
- New endpoints: POST /api/products/{id}/stores (manual add), DELETE /api/products/{id}/stores/{store_id}
- Availability rows carry a source marker (scraper/manual); a scraper check always overrides a manual claim for that store

## 0.21.2

- Adding a product already on the shopping list now increments the existing row instead of creating a duplicate (POST /api/shopping-list merges plain manual adds by product+unit; returns 200 on merge, 201 on create)
- Free-text (noted), recipe-attributed, done, and auto-added rows are never merged

## 0.21.1

- Reconcile-apply links land on category/variant nodes only — never under another SKU
- Recipe availability applies pack counts only to piece (kpl) amounts
- Receipt-commit purchases now trigger the background product linker

## 0.21.0

- Product tree is now arbitrary-depth (category → variant → SKU); stock and recipe availability aggregate the full subtree
- New linker: products are auto-placed in the tree at creation, purchase, and via the reconcile sweep (POST /api/products/reconcile)
- High-confidence AI links apply automatically with a history event; uncertain ones queue in a review list in the Products view
- Confirmed shopping reconcile matches now persist as tree links
- Pack sizes (65g, 10kpl/580g, 3,3dl) are parsed from product names at creation into unit conversions and pack counts
- New GET /api/recipes/{id}/availability endpoint computing per-ingredient stock status
- New staple flag: pantry staples (vesi, suola) always show green in recipes

## 0.20.3

- The product edit form now has an Active checkbox, so products deactivated in bulk operations (e.g. retired group masters) can be reactivated from the UI — previously the flag was only writable via the API. The detail header also shows an Inactive badge when applicable.

## 0.20.2

- Moved the 7d/30d/90d/1y window selector from the Insights page header into the Waste card, where the window it controls actually lives — at page level it read as if it applied to the new Finances cards, which have their own month navigation.

## 0.20.1

- Stock value no longer counts stock left behind on deactivated (retired) products. Phantom lots on inactive products — invisible everywhere else in the app — were inflating the total and surfacing as a bogus "Group master" bar; valuation now applies the same `active = 1` rule as the shopping proposal and runout queries.

## 0.20.0

- New Finances section in Insights: current stock value (total + by product group, lots valued at price paid with product-price fallback; unpriced units surfaced separately) and monthly purchase costs with ‹ month › navigation, top products by spend, and a 12-month trend. Backed by new `GET /api/stats/stock-value` and `GET /api/stats/purchase-costs?year=&month=` endpoints.

## 0.19.1

- "Will run out next 14 days" no longer lists products already at zero stock — those have already run out, so they don't belong in a forward-looking prediction. Affects `/api/stats/runouts` and the digest's `predicted_runouts_14d`.

## 0.19.0

- New stores registry and per-store product availability API (`PUT /api/stores/{id}`, `PUT /api/products/{id}/availability`), written by HA-scraper.
- Products responses now include a `stores` array with per-store assortment availability and price.

## 0.18.1
- Shopping-list suggestions now round up to whole units. Both the consumption-velocity proposal and the purchase-cadence suggestion previously surfaced fractional amounts (e.g. 2.3), which made no sense on a shopping list — the suggested quantity is now ceil'd so it's always a whole number.

## 0.18.0
- Shopping-list brand pinning is now persistent per product. Pinning a row sets a `pin_brand` preference on the product (the new single source of truth), so the pin survives ticking the item off and re-adding it later — and every add path (manual, recipe, auto-restock) inherits it without being asked. A row's `pinned` is derived from the product, and the cross-brand AI reconcile pass excludes any product whose brand is pinned. Existing pinned rows are migrated into the new product preference on upgrade.

## 0.17.1
- New `POST /api/stock/correct-purchase` endpoint for undoing an over-scan during a shopping session. Unlike `/stock/consume` (FIFO + logs a `consume` event), it removes stock newest-lot-first and reduces the matching recent `purchase` history events — so scanning 2 by mistake then dialing back to 1 reads as a clean net purchase of 1, with no phantom consumption in the history or waste/consume stats.

## 0.17.0
- Smarter shopping list: buying a *different brand of the same product type* now fulfils a list item. After a barcode shopping session, the new `POST /api/shopping-list/reconcile` endpoint asks the AI whether any item bought this trip is a variation (different brand or pack size, same type) of a remaining list item — e.g. you listed one Gouda but bought another, or any Béarnaise for a listed Béarnaise. It returns proposals only (never mutates); confirmed matches are applied via `POST /api/shopping-list/reconcile/apply`, which decrements the matched rows. Exact per-scan matching (`consume_shopping_for_purchase`) is unchanged and runs first; the AI pass only handles leftovers and never double-counts. Guards: confidence threshold (low-confidence dropped), at-most-once per row/bought item, hallucinated ids rejected, and graceful `ai_available: false` when the AI is offline so "finish" never fails.
- New per-item `pinned` flag on shopping list rows (default off). A pinned row wants that exact product and is excluded from cross-brand matching.
- Newly created ungrouped products (e.g. a brand-new brand scanned while shopping) are AI-placed under the correct type-parent in a background thread; skipped when no AI provider is configured, gated by the `autoplace_on_create` config key.

## 0.16.4
- Fix: partially restocking an auto-added shopping item no longer leaves it frozen at the original quantity. An auto-added row (created when stock drops below `min_stock_amount`) represents the remaining deficit, but `sync_auto_shopping` only ever inserted the full deficit or deleted the row once fully restocked — it never updated the amount in between. So buying 2 of a 3-needed item left the list still showing 3 (the `consume_shopping_for_purchase` decrement path deliberately skips auto-added rows). `sync_auto_shopping` now shrinks an existing auto-added row to the current deficit on every stock change, so the same partial purchase now reads 1. Manual rows are unchanged (still decremented on purchase); the row is still removed entirely once stock reaches the threshold.

## 0.16.3
- Cooking a recipe (and "add missing to shopping list") no longer dumps nameless `#<id>` / "Unknown" rows onto the shopping list. The recipe cook and to-shopping paths now cache the product's display name in `ha_item_name` at insert time, the same way the manual and auto-add paths already did. Shopping-list consumers (HA-stock, the `todo.storage_shopping_list` entity) only load *active* products, so a row bound to an inactive stub product — common for recipe ingredients auto-created during scraping — had no name to show. A one-time migration backfills `ha_item_name` for existing rows whose product still exists, fixing already-queued items.

## 0.16.2
- Reverted shopping-list todo `create` (added in 0.16.0). HA's `todo.add_item` can't return a structured result, so an agent calling it via the REST API got an opaque HTTP 500 on any name that didn't resolve to a product (the common case, e.g. English or unknown terms) — worse than the original "not supported". The shopping-list todo is read/check/delete only again; agents add via the `ha_storage.add_to_shopping_list_by_name` service, which returns `status` (added / ambiguous / not_found) they can act on.

## 0.16.1
- Shopping-list todo create now raises `ServiceValidationError` (not `HomeAssistantError`) for an unknown/ambiguous/blank product name, so callers get a clean error message (e.g. "No Storage product matches 'X'. Add the product first…") instead of a generic HTTP 500 with a logged traceback. Genuine backend failures still raise `HomeAssistantError`.

## 0.16.0
- The Storage shopping-list todo entity (`todo.storage_shopping_list`) now supports adding items (`todo.add_item` / "create"). The item's free-text summary is resolved to an existing Storage product — exact match first, then substring — the same resolution as `ha_storage.add_to_shopping_list_by_name`, so AI assistants and the HA todo UI can add to the shopping list naturally. An ambiguous or unknown name raises a clear error instead of adding a product-less entry (it suggests searching/adding via the scraper). Previously create was disabled, so `todo.add_item` failed with "Entity does not support action".

## 0.15.0
- New `ha_storage.add_to_shopping_list_by_name` service for AI agents: resolves a free-text product name (Finnish or matched) to an existing Storage product with a deterministic case-insensitive match — exact match first, then substring — and adds it to the shopping list by reusing the standard `POST /api/shopping-list` path. Supports a response: returns `status: "added"` with the matched product, `"ambiguous"` with a candidates list when several products match, or `"not_found"` when nothing matches. The service never creates products; on `not_found` the caller is expected to chain `scraper.search_products` + `scraper.add_product` and retry. Fields: `name` (required), `amount` (default 1), `note` (optional). No schema or REST change — the resolution helper is a pure, separately unit-tested function in the integration.

## 0.14.1
- AI optimize can now group a kept-in-stock product under a parent. Previously, `_phase2_details` silently skipped parent assignment for any product with `min_stock_amount > 0`, leaving kept products ungrouped — a leftover Grocy assumption (Grocy ignored min_stock on a child that still had a parent_id). HA-Storage has no such limitation, so the guard is removed: kept products are grouped under their assigned parent like any other, and keep-status is preserved on the child. Category (`product_group_id`) assignment is unchanged.

## 0.14.0
- Products page: add a picture to a product by hand — from both the "New Product" modal and the edit form. Pick an image file or take a photo (📷 uses the device camera on mobile), preview it inline, and replace or remove it later. Pictures upload only when you save, so cancelling never leaves stray files; replacing or removing a picture deletes the previous file from disk. Manually-added images are stored as `product_<token>.<ext>` so they never clash with scraper-fetched `<ean>` images. Frontend-only; no API or schema change.

## 0.13.0
- New `GET /api/shopping-list/cadence-suggestions` endpoint: suggests re-buys from **purchase cadence** rather than consumption velocity. For products kept in stock (`min_stock_amount > 0`, always considered) or bought ≥ `min_purchases` times in the last `lookback_days`, it learns the mean interval between `purchase` events in `stock_history` and surfaces a product when today is within ±`window_days` of its expected next purchase (last purchase + mean interval). Defaults: `lookback_days=180`, `window_days=7`, `min_purchases=3`. Needs ≥ 2 purchases in the window to derive an interval. Excludes items already on the shopping list and items still well-stocked (current qty at/above the keep-in-stock threshold, or — for non-staples — at/above the typical purchase amount). Overdue-by-more-than-a-week items drop off and resurface once the next purchase resets the anchor. Complements, and is independent of, the consumption-velocity `/shopping-list/proposal`. No schema change.

## 0.12.9
- Fix: manually adding a product to the shopping list and then scanning it after purchase no longer leaves the row behind. `consume_shopping_for_purchase` previously matched on `(row.unit_id IS NULL AND call.unit_id IS NULL) OR row.unit_id = call.unit_id`, which never fired for the realistic flow: the HA-stock frontend omits `unit_id` on the shopping-list POST (stored as NULL), but `add_stock` resolves a missing `unit_id` on the scan POST to the product's default (non-NULL). Asymmetric NULL handling → no match → row untouched. The match is now `row.unit_id IS NULL OR row.unit_id = call.unit_id`: a row that didn't pin a specific unit matches any purchase of the same product. Existing behaviour for rows with an explicit unit is unchanged (a `unit_id=L` row still won't be cleared by a `unit_id=kpl` scan). Bug affected every manual shopping-list entry since the helper was introduced — no existing test caught it because the suite always passed `unit_id` on both sides.

## 0.12.8
- `Product` model gains `children_stock_amount` and `children_stock_opened` — the sum of stock entries on immediate child products. Surfaces in `GET /api/products` (CTE-joined per row) and `GET /api/products/{id}`. Lets the Products list UI show a parent's category total (own + children) so a "Punasipuli" parent with stocked SKU children renders e.g. `2 ↓` instead of `–`, with the breakdown in a tooltip. `stock_amount` semantics are unchanged (still own-only) so low-stock alerts, shopping list, and other consumers that care about the specific SKU keep their current behaviour. Pure-leaf rows have `children_stock_amount=0` and render exactly as before.

## 0.12.7
- `GET /api/products` now includes aggregated `stock_amount` and `stock_opened` per row (LEFT JOIN onto the `stock` table). The endpoint previously returned raw `products` rows with no stock data, so the frontend's product list rendered `–` in the Stock column for every product even when `GET /api/products/{id}` showed real stock. The base `Product` model gains `stock_amount: float = 0` and `stock_opened: float = 0` (additive — no breaking changes for existing consumers).

## 0.12.6
- Revert 0.12.5: bind uvicorn back to `0.0.0.0`. The Supervisor container has `bindv6only=1`, so the dual-stack `::` bind only listened on IPv6 — the local nginx wait loop and upstream proxy (both targeting `http://127.0.0.1:8100`) got connection-refused on every health check, leaving Storage looking dead to its own ingress. The original IPv6 upstream-refused churn in sibling addons will be addressed client-side instead.

## 0.12.5
- uvicorn now binds to `::` (dual-stack) instead of `0.0.0.0`. Docker's embedded DNS returns both A and AAAA records for the add-on container, so IPv6-capable clients (nginx in HA-stock / HA-recipes / HA-print, plus any HACS integration) were repeatedly hitting `connect() failed (111: Connection refused)` against the AAAA endpoint and silently falling back to IPv4 — clean in the response but loud in the upstream logs. Binding dual-stack makes the AAAA endpoint answer too, eliminating the connection-refused churn.

## 0.12.4
- Buying a tracked product now clears matching **manual** shopping list rows automatically. `POST /api/stock/add` decrements every non-done manual row (`auto_added = 0`) for that product whose unit matches the purchase, oldest-first; rows that reach amount 0 are hard-deleted, and any leftover spills into the next matching row. Unit mismatches are skipped — no automatic conversion. Auto-added rows continue to be managed by the existing `sync_auto_shopping()` against `min_stock_amount`, so the two mechanisms cover disjoint sets.

## 0.12.3
- Per-ingredient `specificity` (`loose` | `strict`) on recipe ingredients. **Loose** (default, prior behavior) lets a child of the linked parent product satisfy the recipe — any cheese under a "Juusto" parent covers a generic "cheese" call. **Strict** requires the exact linked product, so a recipe specifying parmesan no longer reports as in-stock just because gouda is on hand. Stock-amount aggregation in `GET /api/recipes/{id}` is gated on this flag; the new column is added via lazy `ALTER TABLE` and a one-shot heuristic backfill upgrades loose rows to strict when the stored note text matches an existing child product name (e.g. "parmesan" under a "Juusto" parent → relink to Parmesan child + strict).
- `IngredientCreate` / `IngredientUpdate` / `Ingredient` Pydantic models accept and return `specificity`. Recipe detail UI gains a per-row strict/loose toggle.

## 0.12.2
- Add **"What's new"** popup — when you open Storage after an update, a dismissable modal shows the changelog entries for every version released since your last visit. Markers persist per-browser via `localStorage` (`storage_whatsnew_lastSeen`); first visit silently marks the current version as seen so users don't get a wall of historical changelog on first install

## 0.12.1
- Dashboard "Low Stock Alerts" now correctly lists products whose stock is below `min_stock_amount`, including those that are completely out of stock. The `/stock` endpoint drops products with zero `total_amount` via its `HAVING` clause, so the dashboard now joins the product list against the stock map locally instead of relying on `/stock` alone.

## 0.12.0
- Predictive insights. `GET /api/stats/runouts?horizon=N` returns products predicted to deplete within N days, using the same 8-week consumption-velocity model that drives the shopping proposal — but without the proposal's "only opted-in products" filter so the dashboard can show all upcoming runouts. New helper `consumption_stats.predicted_runouts` is the shared core.
- `GET /api/stats/digest` returns a single bundle for HA notifications: monetary waste (30d), expiring lots (7d), predicted runouts (14d), and top spoilers. Backed by `consumption_stats.weekly_digest`.
- New helper `consumption_stats.expiring_within(days)` mirrors the FIFO order of `/stock/entries` for digest consumption.
- HACS integration (manifest 0.3.0): coordinator fetches `/api/stats/digest` and exposes three new sensors — `sensor.storage_waste_value_30d`, `sensor.storage_expiring_this_week`, `sensor.storage_predicted_runouts` — with item-level breakdowns in attributes. New HA service `ha_storage.get_weekly_digest` returns the digest as a service response, ready to pipe into `notify.*` automations. Older add-ons missing `/stats/digest` degrade gracefully (sensors stay at 0, no UpdateFailed).
- Insights tab "Will run out next 14 days" and "Expiring this week" cards activate against the new endpoints.

## 0.11.0
- Monetary waste tracking. Products gain an optional `unit_price` (and `unit_price_currency`, default EUR). Stock lots gain a `price_paid` snapshot taken at add time so historic waste valuation doesn't drift when product defaults change — same invariant as the 0.9.0 `best_before_days` snapshot.
- `stock_history` rows now snapshot a per-event `unit_price` too: `purchase` events get the lot's paid price; lot-targeted `spoil` events get the lot's `price_paid` (falling back to the product's `unit_price` at event time); aggregate `consume`-as-spoil events get the product's current `unit_price`. NULL means "valuation unknown" — the waste endpoint counts these toward amount but not value.
- New `GET /api/stats/waste?days=N` returns total amount + total value + breakdowns by product, location, and category, plus a weekly value-lost series. Joins `stock_history.unit_price` preferred, with `products.unit_price` fallback for older rows.
- `POST /api/receipts/commit` accepts an optional `price_paid` per line (treated as the *total* for that line; divided back to per-unit before snapshotting onto the lot).
- Frontend: Insights tab's waste tile activates and shows "wasted €X this window" with by-product / by-location breakdowns and a sparkline. Product form gains a unit price input; Stock add form gains a per-lot price-paid input.
- Schema migration is purely additive — existing rows return NULL and the UI handles that as "price unknown".

## 0.10.0
- New `📈 Insights` tab. The Dashboard kept its quick-action role; Insights is the analytical view.
- Time-window selector (7d / 30d / 90d / 1y) drives every section on the page.
- Sections: top consumed, top purchased, spoilage breakdown (with daily trend sparkline), and a per-product event timeline drill-down. Two scaffold sections — monetary waste and predicted runouts — appear empty for now and light up automatically when the matching backend endpoints land in upcoming releases.
- Charts use `recharts`; styling follows the brand palette (Cobalt for primary series, International Orange for highlights, danger red for spoilage). First shared `src/components/charts/` directory establishes the pattern for further frontend modularization.
- No backend changes in this release — uses the existing `/api/stats/*` endpoints.

## 0.9.4
- Dashboard "Expiring Soon" panel now actually works. It was reading from the aggregated `/stock` endpoint which has no per-lot `best_before_date`, so the filter always evaluated to false and the panel was permanently stuck on "No products expiring 👍". Now reads from `/stock/entries?expiring_within_days=7`.
- Expired items (past best-before date) show up in the same panel — they are more urgent than upcoming-expiry items, not less. Renamed to "Expiring or expired" with appropriate red styling for already-past-due lots.
- Backend `GET /stock/entries?expiring_within_days=N` dropped its lower-bound clause; the filter now means "best_before_date ≤ today + N" (includes already-expired). The `expired=true` flag still works for "strictly past due" queries.

## 0.9.3
- **Semantic switch:** `best_before_days` is now the authoritative per-lot value; `best_before_date` is a derived/cached function of `purchased_date + best_before_days`. This guarantees the displayed columns are always internally consistent — `Scanned + BB (days) == Expires`, always.
- `POST /stock/add`: a user-supplied `best_before_date` is converted into a per-lot `bb_days` value (`override − purchased`) and stored. The override date is preserved exactly; `bb_days` reflects the realized interval for this lot, not the product default. Negative or zero diffs are accepted ("expires today" / "already expired on import").
- New always-on, idempotent migration pass: rows where `best_before_date != purchased_date + best_before_days` are realigned in place. Self-heals legacy import drift on every init; no-op once consistent. Replaces the two one-shot repair passes from 0.9.1 and 0.9.2 (which trusted the stored date over the days — wrong direction).

## 0.9.2
- Rewrote sentinel `best_before_date` values from pre-0.9.0 imports. Lots whose stored expiry is past the year 2100 (e.g. `2999-12-31`, a common "no real expiry" sentinel from receipt OCR / barcode lookup paths) now get both their expiry date AND `best_before_days` rewritten to `purchased_date + product.default_best_before_days`. The product's stated policy is more trustworthy than a clearly-bogus stored value.
- One-shot, gated by `_meta.bbd_sentinel_repair_v1`, bounded by a `created_at` cutoff. Lots with plausible (under ~75-year) expiry dates are untouched.

## 0.9.1
- Fixed migration backfill of `best_before_days` for pre-0.9.0 stock rows. Previously the column was stamped from the product's current default, which produced misleading values for lots with an imported or user-set `best_before_date` (e.g. a `2999-12-31` sentinel showed `BB (days) = 365` while `Expires = 31.12.2999` — three columns telling three stories).
- `best_before_days` is now derived from the lot's own `(purchased_date, best_before_date)` pair when both are present, falling back to the product default only when the lot has no expiry date.
- One-shot repair pass on first init after upgrade: rows where `best_before_days` disagrees with the date pair get recomputed in place. Bounded by a `created_at` cutoff so post-upgrade lots are never touched. Tracked via `_meta.bb_days_repaired_v1`.

## 0.9.0
- Strengthened expiry tracking. Each stock lot now snapshots `(purchased_date, best_before_days)` at add time, so a later edit to a product's `default_best_before_days` does not retroactively shift existing stock.
- Fixed FIFO ordering. `consume`, `open`, and `transfer` now sort by `best_before_date ASC` with NULL dates LAST (was first), tie-breaking by `purchased_date` then `id`. Previously a no-expiry lot would be eaten before a real one.
- `POST /stock/spoil/{lot_id}` — new endpoint. Targets a specific lot (whole or partial amount) and logs a `spoil` history event tied to that lot.
- `POST /stock/add` accepts an optional `purchased_date` override, for receipt imports and manual backfill.
- `StockEntry` responses gain `best_before_days`.
- Storage frontend lot inspector now shows `Scanned`, `BB (days)`, `Days left`, plus a per-lot Spoil button. The Dashboard "Expiring soon" panel labels each row with "scanned Nd ago".
- Migration is automatic and idempotent: new column added to `stock`, existing rows backfilled from each product's current `default_best_before_days`, FIFO index created. Live `best_before_date` values are not recomputed.

## 0.8.2
- Scraper auto-detection: storage's s6 startup script and nginx proxy now look for the new `scraper` slug (matches HA-scraper 2.0.0) instead of the old `grocy_scraper`. Missed in 0.8.1
- Pure infra change; the `/api/migrate/grocy` endpoint is unchanged

## 0.8.1
- Docs: dropped legacy "Replaces Grocy + Barcode Buddy" framing from README and copilot-instructions — the codebase is its own thing, not a migration target
- Docs: removed vestigial Barcode Buddy mentions; the barcode queue is described on its own merits
- Code unchanged. The `/api/migrate/grocy` endpoint and `migrate_from_grocy` helper stay — they're the import path FOR users coming from a Grocy install, where the word is accurate

## 0.8.0
- Feature: cook a recipe. New `POST /api/recipes/{id}/cook` deducts ingredients from stock (FIFO by best-before, same path `/stock/consume` uses) and queues any shortfall on the shopping list with a "Reseptistä: <name>" note linked back to the recipe
- Optional `servings` body param scales every ingredient amount proportionally to the recipe's stored servings count
- Unit conversion: each ingredient's amount is converted from the recipe's unit to the product's default stock unit via the existing `unit_conversions` BFS. Ingredients with no conversion path land in `unmatched` rather than being silently skipped
- Per-ingredient `consume` events are logged to `stock_history` so the predictive shopping proposal (0.6.0) sees recipe-driven consumption in its velocity model

## 0.7.0
- Feature: receipt OCR. New `POST /api/receipts/parse` accepts a base64-encoded receipt image and returns parsed line items via Claude vision, each enriched with a suggested product match (token-overlap + SequenceMatcher) and confidence score
- Feature: `POST /api/receipts/commit` batch-adds confirmed lines to stock (creates entries via the existing `/stock/add` semantics, logs `purchase` events to `stock_history`)
- AI: new `call_ai_vision_json` in `ai_client.py` — Claude-only for now; raises `503` on the parse endpoint when `ai_provider != claude` or `claude_api_key` is unset
- Models: new `ReceiptParseRequest`, `ReceiptParseResponse`, `ReceiptCommitRequest`, `ReceiptCommitResponse`
- Prompt embedded in `receipt_parser.py` is Finnish-grocery-aware (K-Ruoka / S-market / Lidl / Prisma); skips totals, discounts, loyalty rows; preserves Finnish capitalisation in `raw_text`

## 0.6.0
- Feature: predictive shopping proposal. New `GET /api/shopping-list/proposal` returns products predicted to deplete within a configurable horizon based on consumption velocity over a lookback window
- For every active product with `min_stock_amount > 0`, the proposal computes mean weekly consume rate from `stock_history` consume events and predicts days-to-zero from the current total stock
- Products already on the shopping list (done = 0) and products with no consume history in the lookback window are excluded
- Query params: `lookback_weeks` (1–52, default 8), `horizon_days` (1–30, default 7); response includes `weekly_rate`, `days_to_zero`, `suggested_amount` (max of `min_stock_amount` and two weeks at current rate), and a Finnish reasoning string per row sorted by urgency

## 0.5.5
- Fix: shopping list auto-sync now runs server-side every 5 minutes, independent of the HA integration. Previously the only triggers were `/stock/*` writes and the integration coordinator, so users without the integration could see stale auto-added rows linger forever after restocking via the UI's stock-amount picker or after lowering `min_stock_amount`
- Fix: editing `min_stock_amount` or `active` on a product now triggers an immediate sync — raising the threshold adds rows, lowering it (or deactivating the product) removes auto-added rows for products that are now considered fine
- Background task: a `_periodic_shopping_sync` coroutine starts in the FastAPI lifespan, runs the first reconciliation 15s after startup, then every 300s

## 0.5.4
- Fix: shopping list now correctly removes auto-added rows when stock is replenished. Previously items would only be added when stock dropped below `min_stock_amount` and lingered on the list forever, even after restocking
- Feature: backend-side shopping list reconciliation. Adds a row (with `auto_added = 1`) for every active product whose total stock is below `min_stock_amount` and has no existing shopping_list entry, and deletes auto-added rows whose product is back at or above the threshold (and not yet checked off)
- API: `POST /api/shopping-list/sync` runs the reconciliation on demand and returns `{added, removed}` counts
- Hook: `/stock/add`, `/stock/consume` and `/stock/{id}` (delete with spoil reason) automatically trigger the sync, so scanning a barcode or consuming stock keeps the list in sync without polling
- Integration: HA-Storage custom component pings `/shopping-list/sync` at the start of every coordinator refresh so the periodic 5-minute poll catches drift even when no scan happens

## 0.5.3
- Optimize page: new "Ungrouped only" checkbox runs an incremental AI optimize that targets only the products that currently have no `product_group_id`, seeding the AI with the existing groups and parent products so each ungrouped item is slotted into the best-fitting existing group instead of inventing new ones
- API: `POST /api/ai/optimize` accepts `{"ungrouped_only": true}` — server resolves the candidate set server-side; returns 400 when there are no ungrouped products
- UI: "Fresh naming" checkbox is disabled while "Ungrouped only" is on (no-op for incremental runs) so the two modes don't appear conflicting

## 0.5.2
- Fix: AI optimize incremental run could leave a newly-added product ungrouped even though it returned a category. The `product_group_id` write was nested inside the "has external parent" branch, so it was skipped whenever the AI returned `group_name: null` (truly unique product) or a parent name that resolved to the product itself (self-parent skip — common for a single freshly-added product). The category assignment is now persisted independently of parent linkage so single-fire optimize properly slots new products into the best-fitting existing product group, and still parents them when applicable

## 0.5.1
- API: `POST /api/stock/consume` now accepts a `spoiled: true` flag — when set, the operation is recorded in history as a `spoil` event instead of `consume` so spoilage statistics include quantity-based discards (not just full-row deletes)

## 0.5.0
- Feature: stock movement history — every purchase, consume, open, transfer and spoil event is now recorded in a new `stock_history` table
- API: `GET /api/history`, `GET /api/history/product/{id}`, `DELETE /api/history/{id}` for the audit log (filters: product_id, event_type, since, until, limit)
- API: `GET /api/stats/summary`, `/stats/top-consumed`, `/stats/top-purchased`, `/stats/spoilage`, `/stats/timeline`, `/stats/product/{id}` for analytics
- API: `DELETE /api/stock/{id}?reason=spoiled` now logs a `spoil` event with the discarded amount
- API: `note` field accepted on `/api/stock/add`, `/consume`, `/open`, `/transfer` and stored on the matching history event
- UI: new History tab with filter UI (product, event type, date range)
- UI: Dashboard now shows Top Consumed (30d) and Recent Purchases widgets
- UI: Product detail panel includes a Recent History section
- Migration: existing stock rows are backfilled as `purchase` events on first start (gated via `_meta.history_backfilled`)

## 0.4.1
- API: `POST /api/shopping-list` now accepts and persists an `auto_added` flag (default `false`); previously the column was always written as `0` even when callers asked for `true`, so the flag did not survive a re-fetch

## 0.4.0
- Companion HACS integration `ha_storage` now ships side-by-side at the repo root — install via HACS to get the Storage sidebar panel, sensors (`products_total`, `low_stock`, `expiring_soon`, `expired`, `shopping_pending`, `barcode_queue`, `optimize_status`), a `todo.storage_shopping_list` entity, and the `ha_storage.add_to_shopping_list` / `consume_stock` / `run_optimize` services
- API: new `GET /api/stock/entries` endpoint returns all stock entries joined with product name; supports `expiring_within_days` and `expired` filters
- API: new `GET /api/ai/optimize` endpoint (no task id) returns the running or most recent optimize task summary, or `idle`
- Breaking: removed the legacy in-add-on HA bridge (`ha_sync.py`) and the `/api/shopping-list/ha-sync`, `/api/shopping-list/ha-status`, `/api/stock-list/ha-sync`, `/api/stock-list/ha-status` endpoints — use the new HACS integration instead

## 0.3.32
- `ai_provider` schema changed to dropdown (list) — renders as radio buttons in HA add-on options instead of free text

## 0.3.31
- Apply GlitchyRee design system: brand orange active tabs, cobalt primary "Add Product" button, self-hosted Space Grotesk/Inter/JetBrains Mono
- Add CSS design tokens at src/styles/design-tokens.css
- Wire Tailwind theme.extend to expose brand.* / semantic.* / font-display utilities

## 0.3.30
- Feature: "Add to Stock" and "Transfer" product selector replaced with fuzzy-search combobox — type to filter with instant suggestions, keyboard-navigable, replaces the full product dropdown

## 0.3.29
- Feature: Product image thumbnail endpoint `GET /api/files/products/thumb/{filename}` — serves a 128×128 JPEG compressed thumbnail; generated lazily on first request and cached; backwards compatible with all existing product images; thumbnails also generated eagerly on new uploads; thumbnail removed automatically when original is deleted

## 0.3.28
- Fix: recipe ingredients no longer break after optimize — fixed name_to_product collision where duplicate-name parents caused recipe-linked parents to be lost from the lookup, resulting in new parent IDs that orphaned recipe references
- Fix: Phase 3 recipe repair now re-links stale recipe ingredient product_ids to current parent products when IDs change after optimize restructuring
- Fix: Phase 3 re-link handles deduplication (won't create duplicate recipe_id + product_id rows)

## 0.3.26
- Feature: "Fresh naming" checkbox in Optimize — when checked, the AI invents all parent product names from scratch instead of being seeded with previous parent names

## 0.3.25
- Fix: Phase 2 optimizer now returns a JSON object example in prompt to prevent Gemini from returning a list
- Fix: Phase 1 + Phase 2 now recover automatically when AI returns a list with "id" fields (list→dict reshape) instead of silently skipping the batch
- Fix: Phase 1 recovery path logs "recovered list→dict (N entries)" so the behavior is visible in logs

## 0.3.24
- Stability: single-flight optimize guard — rejects concurrent optimize requests with HTTP 409 instead of running overlapping jobs
- Stability: SQLite busy_timeout set to 5s (prevents "database is locked" under thread contention)
- Stability: explicit SAVEPOINT/ROLLBACK for pack merge, pack rename, stub merge, orphan repair, and dedup cleanup in optimizer
- Stability: factory reset now uses savepoint to prevent partial wipes on error, with guaranteed foreign_keys restoration in finally block
- Logging: optimize task failures now logged with full traceback

## 0.3.23
- Optimizer Phase 3: recipe integrity repair — merges recipe stubs into matching parent products, fixes orphaned recipe ingredients, deduplicates entries
- Fix: recipe-linked group-master products now preserved in parent name lookup (prevents duplicate parent creation after optimize)
- Fix: case-insensitive parent product matching in optimizer (e.g. "sitruuna" reuses "Sitruuna")
- Fix: pack merge now moves recipe_ingredients to base product before deletion (prevents silent cascade-delete of recipe links)

## 0.3.22
- Optimizer: ALL drinks of any kind always assigned to Fridge/refrigerator (explicit rule, no exceptions)

## 0.3.21
- Fix: optimizer rename-in-place pack conversion now multiplies stock entries by pack_size (e.g. 1 box of 10 eggs → 10 eggs in stock)
- Safety cap: pack_size > 24 is ignored for stock multiplication (prevents package-content numbers like "cotton swabs 200 kpl" from inflating stock)

## 0.3.20
- Fix: optimizer pack conversion now transfers stock to base product (amount × pack_size) before deleting the multi-pack product; previously stock was lost due to CASCADE DELETE

## 0.3.19
- Optimizer: group-master parent products referenced by recipe ingredients are no longer deleted during clean-slate pass (they are still deactivated and excluded from the AI feed)

## 0.3.18
- Fix: remove redundant sub_filter_types text/html in nginx.conf (duplicate MIME type warning)

## 0.3.17
- Fix: optimizer full-mode now seeds Phase 1 with old parent names (collected before deletion) so AI reuses consistent group names across batches instead of inventing fresh ones
- Fix: optimizer loads existing categories as initial context in full mode (same as incremental mode)
- Fix: Phase 2 now logs diagnostic messages when a product is skipped (null group, missing parent ID, self-parenting)
- Fix: set PYTHONUNBUFFERED=1 in s6 run script so optimizer logs appear in HA APP log immediately
- Fix: explicitly pin INFO level on optimizer/ai_client loggers so uvicorn startup config cannot silence them

## 0.3.16
- Optimizer now deactivates ALL parent/group-master products before the AI runs (not just inactive ones)
- Optimizer-created group-master products are deleted immediately before AI batches (fewer tokens wasted)
- Fix: purge deleted parent IDs from name_to_product so Phase 1 creates fresh parents (fixes FOREIGN KEY constraint errors)
- Recipe scraper stub products are unaffected (they have no product_group_id)

## 0.3.15
- Move optimize_batch_size setting to HA add-on config (HA Settings → Add-ons → Storage → Configuration), default 100
- Synced from options.json at startup via sync_from_options
- Removed editable batch size field from Settings web UI

## 0.3.14
- Fix: Settings page config values (batch size, HA entity IDs) never loaded correctly — GET /config returns an array but was read as object; now converted with Object.fromEntries

## 0.3.13
- Smart Stock List: mirror all in-stock products to a HA Local To-do entity (default: todo.smart_stock_list)
- Stock items show name + amount/unit as description; updated on every stock mutation
- Settings: new "Home Assistant Stock List" card with entity ID edit and manual sync button
- Stock list syncs automatically on startup and on every add/consume/transfer/delete stock action
- New API endpoints: GET/POST /stock-list/ha-status and /stock-list/ha-sync

## 0.3.11
- Settings: editable optimize batch size (10–500, default 100) in AI config card
- Batch size is persisted in the config DB and read dynamically at optimize time


- Optimize log now shows AI token usage (in/out) and response time per batch call
- Token/timing lines rendered in cyan in the web UI log view


- Settings: AI card is now read-only (provider + model display only); configure via HA add-on options
- Fix: sync_from_options() now called at startup so HA add-on config always takes effect


- Fix: HA interface AI provider/model settings now always take effect on addon restart (INSERT OR REPLACE instead of INSERT OR IGNORE)
- Fix: Claude can now be selected as AI provider in Settings WebUI
- Fix: Settings WebUI correctly saves Claude API key and model
- Fix: Settings display correctly shows Claude key/model when provider is claude

## 0.3.7
- Optimize: user-defined enforced categories panel (tag/pill UI with add/remove)
- Categories stored in config table as JSON under key optimize_categories
- New API: GET/PUT /api/ai/optimize/categories
- optimizer.py: run_optimize() accepts enforced_categories param; AI strongly prefers them in Phase 1; groups are created even if no products are assigned

## 0.3.6
- AI Optimize tab: full 2-phase AI product optimization moved from Scraper to Storage app
- New backend modules: ai_client.py (Gemini/Claude/Ollama calling), optimizer.py (2-phase pipeline)
- New endpoint: POST /api/ai/optimize (fire-and-poll background job), GET /api/ai/optimize/{task_id}
- New frontend component: Optimize tab with live log streaming and result summary
- Added requests and anthropic to requirements

## 0.3.5
- Persistent service health monitoring: background loop never stops; re-detects scraper if it goes down or moves, reloads nginx only when URL changes

# Changelog

## 0.3.4
- Persistent service probing: if Scraper addon is not found at startup, retry every 30 s in background; reload nginx automatically when found

## 0.3.3
- Fix version always showing 0.0.0: copy config.json into Docker image at /config.json

## 0.3.2
- Fix HA To-do sync: add `homeassistant_api: true` to config.json (was missing, blocked all HA Core API calls)
- Remove unreliable config flow auto-creation of To-do entity (not supported via HA API)
- Settings UI: show HA connection status banner — ✅ Connected or ⚠️ with step-by-step setup instructions
- Add `GET /api/shopping-list/ha-status` endpoint returning token availability + entity existence
- Sync button refreshes status after sync

## 0.3.1
- Smart Shopping List: products below `min_stock_amount` auto-added to shopping list; removed when restocked
- HA To-do sync: shopping list synced to a Home Assistant To-do entity (`todo.smart_shopping_list` by default)
- Auto-creates the HA To-do entity on first use (no manual HA setup needed)
- `POST /api/shopping-list/ha-sync` endpoint for manual full-sync trigger
- 🤖 badge on auto-added shopping list items in the UI
- New "Home Assistant Shopping List" section in Settings with entity config + sync button
- `shopping_list` table: new `auto_added` and `ha_item_name` columns (auto-migrated)

## 0.3.0
- Add Claude AI provider support: `claude_api_key` + `claude_model` in config.json, run script, `_seed_config()`, `/config/ai` endpoint, and `/config/ai-key` endpoint

## 0.2.9
- Add `ai_provider`, `ollama_url`, `ollama_model` to addon config.json schema + options
- `_seed_config()` now seeds Ollama env vars (AI_PROVIDER, OLLAMA_URL, OLLAMA_MODEL)
  into SQLite using INSERT OR IGNORE so Settings UI edits survive restarts

## 0.2.8
- VERSION now read dynamically from config.json instead of hardcoded "0.1.0"

## 0.2.7
- Add `GET /api/config/ai` endpoint returning provider-agnostic AI config
  (`provider`, `api_key`, `model`, `ollama_url`, `ollama_model`)
- Update `GET /api/config/ai-key` to return gracefully when provider is Ollama
- Settings UI: AI provider toggle (Gemini / Ollama); Ollama shows URL + model fields

## 0.2.6
- Barcode lookup (`GET /products/by-barcode/{barcode}`) now returns `matched_pack_size`
  so clients (e.g. Stock app) know how many units to add when scanning a multi-pack barcode

## 0.2.5
- Add Factory Reset button in Settings: wipes all user data (products, stock, barcodes,
  recipes, images) and re-seeds default units, locations, and conversions

## 0.2.4

- Fix Pydantic validation errors: description/note fields now accept NULL from database
- Rewrite Grocy migration: imports barcodes and stock amounts only (products created via Scraper discover)
- Add import_stock_amount field to barcode queue for preserving stock during migration
- Schema migration adds import_stock_amount column to existing databases
- Auto-detect and proxy to Scraper addon — import triggers discover automatically
- Settings UI shows live progress during import + discover pipeline

## 0.2.3

- Add "Include inactive" toggle to Products page
- Parent product dropdown now shows all products (including inactive)

## 0.2.2

- Fix product image upload returning 404 (nginx static asset regex was intercepting /api/files/ requests)
- Fix product delete failing silently when product has recipe ingredients or shopping list entries
- Show error toast when product delete fails

## 0.2.1

- English UI (all Finnish labels translated)
- Dark mode matching Stock and Recipe apps (bg-gray-900/800, emerald accents)

## 0.2.0

- Ingress web UI for database management (React + Vite + Tailwind)
- Multi-stage Docker build: Node 20 builds frontend, nginx serves SPA
- s6-overlay dual service: nginx (port 8099) + FastAPI (port 8100)
- Dashboard with stats, low-stock alerts, expiring-soon
- Full CRUD for products, stock, recipes, shopping list
- Units & conversions, locations, product groups management
- Barcode queue viewer with manual entry
- Settings page with AI config and Grocy migration
- Finnish UI labels throughout
- 10 tab navigation with health-check spinner

## 0.1.0

- Initial release
- SQLite database with products, stock, units, conversions, barcodes, recipes, shopping list
- FastAPI REST API on ingress port 8099
- Grocy migration endpoint
- Image file storage for products and recipes
- Centralized AI key management
