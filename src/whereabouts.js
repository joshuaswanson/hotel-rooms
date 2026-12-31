const { from, paths } = __DISTANT__;
const distant = new Set(paths);
const site = import.meta.env.BASE_URL.replace(/\/$/, '');

/** The address of a file in `public`, given its path from there. */
export const addressOf = (path) => (distant.has(path) ? from : site) + path;
