# Falling Fruit spots: source and license

`spots.db` holds the Falling Fruit locations whose type matches an edible in this app (about
163,000 spots worldwide), built by `scripts/import_fallingfruit.py` from the full database
download on Falling Fruit's data page: https://fallingfruit.org/about/data

- **License:** Falling Fruit's data is licensed CC BY-NC-SA 4.0
  (https://creativecommons.org/licenses/by-nc-sa/4.0/) unless a source says otherwise, and so
  is this derived table: credit Falling Fruit and the original authors and sources, don't use
  it commercially, and share anything built from it under the same license.
- **Imported datasets** (city tree inventories, community maps) keep their own licenses. Each
  spot keeps its author and its source link (`import_link`), and links back to its page on
  fallingfruit.org, where the import and its license are listed.
- **Accuracy:** Falling Fruit provides its data as is and doesn't guarantee it. A mapped tree
  may be gone, mislabeled or on private property.
- Street addresses from the download are not kept.
