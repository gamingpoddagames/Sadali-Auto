# Sadali Auto

Fictional Sinhala love-themed digital creator. Morning 06:30 and night 21:30 Sri Lanka time. Photo-only publishing, with AI image disclosure.

## Setup
Add Actions secrets `FACEBOOK_PAGE_ID` and `FACEBOOK_PAGE_ACCESS_TOKEN`. For fresh AI images, add `OPENAI_API_KEY` (separately billed API) and upload the established portrait as `assets/reference.png`. Alternatively upload unique pre-generated photos as `photos/morning/YYYY-MM-DD.jpg` and `photos/night/YYYY-MM-DD.jpg` for a no-image-API-cost workflow. No random photos or text-only fallback.

Run the workflow manually with publish disabled first. Set repository Actions variable `SADALI_PUBLISH_ENABLED` to `true` only after verification. The workflow checks the Page name and ID, and checks existing published posts before uploading. GitHub schedules can be delayed. Secrets are never printed. Keep this repository private if you do not want your source or images public.

## TikTok Reels
The separate workflow `.github/workflows/sadali-tiktok.yml` prepares a 15-second vertical Reel using three distinct local Sadali photos, Sinhala text animation, and up/down motion. It runs twice per day (08:52 and 17:52 Sri Lanka time), subject to GitHub scheduling delays.

To activate, create/authorize a TikTok developer app with **Content Posting API Direct Post** and approved **video.publish** scope, connect the intended TikTok account, and add a valid user OAuth access token as the GitHub Actions secret `TIKTOK_ACCESS_TOKEN`. Set Actions variable `TIKTOK_PUBLISH_ENABLED=true` only after verifying permissions. The app/account must allow `PUBLIC_TO_EVERYONE`; otherwise the workflow refuses to create a private/draft post. Access tokens expire; configure an authorized refresh-token process for ongoing use. No TikTok account was connected or published to by this code commit.
