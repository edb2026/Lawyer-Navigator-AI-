/* Free legal help (legal aid) — verified 2026-12-20.
 * Every entry was checked against an official or authoritative listing (state agency, city
 * government, state bar foundation, statewide legal-aid directory) and/or the organization's own
 * website. "src" records where. Re-check at least every 3 months: phone lines change.
 * tags: housing, eviction, family, dv (domestic violence), immigration, benefits, consumer,
 *       employment, elder, veterans, health, tax, children, all (general civil legal aid)
 */
window.FREE_HELP = {
  verified: "2026-12-20",
  WA: [
    { name: "CLEAR Hotline — Northwest Justice Project", area: "Statewide", phone: "1-888-201-1014", phone2: "211 (King County)",
      url: "https://nwjustice.org/apply-online", tags: ["all", "housing", "family", "benefits", "consumer", "employment"],
      who: "lowincome", note: "125",
      src: [["Washington State Office of Civil Legal Aid", "https://ocla.wa.gov/node/88"], ["Washington Courts", "https://www.courts.wa.gov/self-help/get-legal-help"]] },
    { name: "CLEAR Senior Line", area: "Statewide · 60+", phone: "1-888-387-7111", url: "https://nwjustice.org/clear-hotline",
      tags: ["elder", "all"], who: "seniors", src: [["Washington State Office of Civil Legal Aid", "https://ocla.wa.gov/node/88"]] },
    { name: "Eviction Defense Screening Line", area: "Statewide", phone: "1-855-657-8387", url: "https://ocla.wa.gov/programs/eviction-defense",
      tags: ["eviction", "housing"], who: "tenants", src: [["Washington State Office of Civil Legal Aid", "https://ocla.wa.gov/node/88"]] },
    { name: "Northwest Immigrant Rights Project", area: "Statewide", phone: "1-800-445-5771", url: "https://www.nwirp.org/get-help/",
      tags: ["immigration"], who: "immigrants", src: [["Washington State Office of Civil Legal Aid", "https://ocla.wa.gov/node/88"]] },
    { name: "Washington LawHelp — legal aid directory & forms", area: "Statewide", phone: null, url: "https://www.washingtonlawhelp.org/get-legal-help",
      tags: ["all"], who: "everyone", src: [["Washington State Office of Civil Legal Aid", "https://ocla.wa.gov/node/88"]] },
  ],
  NY: [
    { name: "MOIA Immigration Legal Support Hotline (NYC Mayor's Office of Immigrant Affairs)", near: ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"], area: "New York City — all 5 boroughs", phone: "800-354-0365", hours: "Mon–Fri 9 AM–8 PM · Sat–Sun 9 AM–5 PM",
      url: "https://www.nyc.gov/site/immigrants/legal-resources/moia-immigration-legal-support-hotline.page", tags: ["immigration"], who: "immigrants", lang: true, how: "moia_how",
      src: [["NYC Mayor's Office of Immigrant Affairs (official page, checked 2026-12-26)", "https://www.nyc.gov/site/immigrants/legal-resources/moia-immigration-legal-support-hotline.page"]] },
    { name: "Legal Services NYC", near: ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"], area: "New York City — all 5 boroughs", phone: "917-661-4500", hours: "Mon–Fri 9:30–4",
      url: "https://www.legalservicesnyc.org/", tags: ["all", "housing", "eviction", "family", "dv", "immigration", "benefits", "consumer", "employment", "veterans", "health"],
      who: "lowincome", src: [["Legal Services NYC (official site)", "https://www.legalservicesnyc.org/"], ["NYC Office of Civil Justice provider list", "https://www.nyc.gov/assets/hra/downloads/pdf/services/civiljustice/HRA-OCJ-Tenant-Legal-Services-Providers.pdf"]] },
    { name: "The Legal Aid Society", near: ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"], area: "New York City — all 5 boroughs", phone: "212-577-3300",
      url: "https://www.legalaidnyc.org/", tags: ["all", "housing", "eviction", "immigration", "benefits", "employment", "children"],
      who: "lowincome", src: [["The Legal Aid Society (official site)", "https://www.legalaidnyc.org/"], ["NYC Office of Civil Justice provider list", "https://www.nyc.gov/assets/hra/downloads/pdf/services/civiljustice/HRA-OCJ-Tenant-Legal-Services-Providers.pdf"]] },
    { name: "NYLAG — New York Legal Assistance Group", near: ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"], area: "New York City", phone: "212-613-5000",
      url: "https://www.nylag.org/gethelp/", tags: ["all", "housing", "dv", "immigration", "benefits", "consumer", "employment", "veterans", "health"],
      who: "lowincome", src: [["NYLAG (official site)", "https://www.nylag.org/"], ["NYC Office of Civil Justice provider list", "https://www.nyc.gov/assets/hra/downloads/pdf/services/civiljustice/HRA-OCJ-Tenant-Legal-Services-Providers.pdf"]] },
    { name: "Neighborhood Legal Services", near: ["Buffalo"], area: "Buffalo & Western New York", phone: "716-847-0650",
      url: "https://nls.org/services/", tags: ["all", "housing", "family", "dv", "benefits"], who: "lowincome",
      src: [["LawHelpNY statewide directory", "https://www.lawhelpny.org/find-legal-help?topic=9739"], ["NLS (official site)", "https://nls.org/services/"]] },
    { name: "Legal Assistance of Western New York (LawNY)", near: ["Rochester"], area: "Rochester, Finger Lakes, Southern Tier", phone: "1-866-781-5235",
      url: "https://www.lawny.org/", tags: ["all", "housing", "benefits", "elder"], who: "lowincome",
      src: [["LawNY (official site)", "https://www.lawny.org/topics"]] },
    { name: "LawHelpNY — find free legal help anywhere in NY", area: "Statewide", phone: null, url: "https://www.lawhelpny.org/",
      tags: ["all"], who: "everyone", src: [["LawNY referral page", "https://www.lawny.org/node/83/who-we-are"]] },
  ],
  FL: [
    { name: "Legal Services of Greater Miami", near: ["Miami"], area: "Miami-Dade, Monroe", phone: "305-576-0080", url: "https://legalservicesmiami.org/",
      tags: ["all", "housing", "consumer", "benefits", "tax", "veterans", "health"], who: "lowincome",
      src: [["Florida Bar Foundation — legal aid programs", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Legal Aid Service of Broward County", near: ["Fort Lauderdale", "Hollywood"], area: "Broward", phone: "954-765-8950", url: "https://browardlegalaid.org/",
      tags: ["all", "housing", "consumer", "immigration", "children", "tax"], who: "lowincome",
      src: [["Florida Bar Foundation — legal aid programs", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Legal Aid Society of Palm Beach County", near: ["West Palm Beach", "Boca Raton"], area: "Palm Beach", phone: "561-655-8944", url: "https://legalaidpbc.org/",
      tags: ["all", "family", "elder", "health", "children", "immigration"], who: "lowincome",
      src: [["Florida Bar Foundation — legal aid programs", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Community Legal Services", near: ["Orlando"], area: "Orlando & Central Florida (12 counties)", phone: "1-800-405-1417", url: "https://clsmf.org/",
      tags: ["all", "consumer", "dv", "elder", "family", "housing", "benefits", "veterans"], who: "lowincome",
      src: [["Florida Bar Foundation — legal aid programs", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Bay Area Legal Services", near: ["Tampa", "St. Petersburg", "Clearwater"], area: "Tampa Bay area; seniors & veterans statewide", phone: "813-232-1343", url: "https://bals.org/",
      tags: ["all", "housing", "family", "elder", "veterans"], who: "lowincome",
      src: [["Florida Bar Foundation — legal aid programs", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Florida Rural Legal Services", near: ["Fort Myers", "Lakeland"], area: "Lee, Palm Beach, Polk and 10 more counties", phone: "1-888-582-3410", url: "https://frls.org/",
      tags: ["all", "eviction", "housing", "benefits", "family", "immigration", "elder"], who: "lowincome",
      src: [["Florida Bar Foundation — legal aid programs", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Florida Senior Legal Helpline", area: "Statewide · 60+", phone: "888-895-7873", url: "https://bals.org/senior-legal-helpline",
      tags: ["elder"], who: "seniors", src: [["Florida Bar Foundation — statewide hotlines", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Statewide Domestic Violence Legal Hotline", area: "Statewide", phone: "1-800-500-1119 ext. 3", url: "https://www.myflfamilies.com/services/abuse",
      tags: ["dv", "family"], who: "survivors", src: [["Florida Bar Foundation — statewide hotlines", "https://thefloridabarfoundation.org/florida-legal-aid-programs"]] },
    { name: "Florida Law Help — statewide legal aid directory", area: "Statewide", phone: null, url: "https://www.floridalawhelp.org/",
      tags: ["all"], who: "everyone", src: [["ACLU of Florida legal resources list", "https://www.aclufl.org/app/uploads/2026/08/DRAFT-Legal-Resources-Doc-For-Final-Approval.pdf"]] },
  ],
};

/* Which tags fit each problem category (used to pick relevant organizations in the chat). */
window.FREE_TAGS_FOR = {
  "car-accident": null, "personal-injury": null, "medical-malpractice": null,   // legal aid rarely takes injury cases
  "criminal-defense": "public-defender",
  immigration: ["immigration"], "immigration-detention": ["immigration"], "workers-comp": null, "landlord-tenant": ["housing", "eviction"], dui: "public-defender", traffic: ["all"], disability: ["benefits"], family: ["family", "dv"], employment: ["employment"],
  "real-estate": ["housing", "eviction"], bankruptcy: ["consumer"], "consumer-protection": ["consumer"],
  "estate-planning": ["elder", "all"], business: ["all"], "civil-litigation": ["all"],
};
