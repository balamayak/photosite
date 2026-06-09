# PhotoSite Vercel deployment

This project now includes a Vercel-ready structure:

- static site files: `index.html`, `gallery.html`, `admin.html`
- serverless API routes: `api/gallery.js`, `api/upload.js`, `api/delete-image.js`
- Vercel config: `vercel.json`

## Deploy to Vercel

1. Install Node.js and npm on your machine.
2. In the project folder, run:
   `npm install`
3. Create the required env vars in Vercel:
   - `POSTGRES_URL` from Vercel Postgres
   - `BLOB_READ_WRITE_TOKEN` from Vercel Blob
4. Deploy with:
   `npx vercel --prod`

## Notes
- The upload and gallery APIs are now serverless and ready for Vercel.
- The existing local Python server is no longer required for deployment.
