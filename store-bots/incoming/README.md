# Incoming images

ChatGPT saves finished art here when it commits files in the repo:

`store-bots/incoming/<job-stem>/`

`<job-stem>` matches the job file without `.md`, for example `2026-12-07-am`.

The same files can live in the Google Drive folder `VPC Store Bots - ChatGPT Images` (https://drive.google.com/drive/folders/1hagBc9P3odR7BveTlmooBpYGnVbEznyK) inside a subfolder of that same name. The script checks this repo folder. Store Director also looks at the Drive subfolder.

## manifest.json

```json
{
  "job": "2026-12-07-am",
  "contains_logo": false,
  "contains_brand_name": false,
  "contains_copyrighted_marks": false,
  "files": [
    {
      "file": "poster.png",
      "role": "poster",
      "width_px": 5400,
      "height_px": 7200,
      "wording": "The morning can be gentle."
    },
    {
      "file": "mug-wrap.png",
      "role": "mug_wrap",
      "width_px": 2475,
      "height_px": 1155,
      "wording": "The morning can be gentle."
    }
  ]
}
```

`role` is `poster` or `mug_wrap`. The wording matches the job. Poster pixels are 2:3, preferably 5400x7200. The mug wrap is 2475x1155.
