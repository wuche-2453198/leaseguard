// Optional offset keeps an existing developer server and its database untouched.
export const uiUrl = (index=0) => "http://127.0.0.1:" + (5170 + index + Number(process.env.LG_E2E_OFFSET ?? 0));
