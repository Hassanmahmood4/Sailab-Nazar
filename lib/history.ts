/**
 * The seasonal record, from `GET /history/{province}/{district}`.
 *
 * The one number on the site with real observations behind it: the chance a
 * district records a major flood across a whole monsoon, fitted on NASA
 * POWER rainfall since 1981 and NDMA/PDNA damage reporting since 2010. Kept
 * deliberately apart from the daily forecast in `predict.ts`, which runs on
 * simulated hydrology — merging them would hide which half is evidence.
 *
 * Never throws. The forecast is the answer; this is context beside it, so a
 * service without the seasonal bundle simply shows nothing.
 */

const API = process.env.NEXT_PUBLIC_API_URL;
