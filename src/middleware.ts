import { NextResponse, type NextRequest } from "next/server";

// Name of the httpOnly session cookie set by the FastAPI backend (backend/config.py COOKIE_NAME).
const SESSION_COOKIE = "yta_session";

// Pages only for logged-out visitors, and pages that need a login.
const AUTH_PAGES = ["/login", "/register"];
const APP_PAGES = ["/dashboard", "/channels", "/compare", "/ideas", "/weekly", "/images", "/posts", "/keys"];

const startsWithAny = (path: string, prefixes: string[]) =>
  prefixes.some((p) => path === p || path.startsWith(p + "/"));

/**
 * Redirects before the page renders, so there's no flash of the wrong page.
 *
 * Only checks that the cookie exists; the backend verifies it on every API call. If a cookie is
 * stale (expired, user deleted), the backend deletes it on the first 401, so the next navigation
 * lands on /login normally. That's what prevents a /login ⇄ /dashboard redirect loop.
 */
export function middleware(req: NextRequest) {
  const { pathname, search } = req.nextUrl;
  const loggedIn = Boolean(req.cookies.get(SESSION_COOKIE)?.value);

  if (loggedIn && startsWithAny(pathname, AUTH_PAGES)) {
    return NextResponse.redirect(new URL("/dashboard", req.url));
  }
  if (!loggedIn && startsWithAny(pathname, APP_PAGES)) {
    const url = new URL("/login", req.url);
    url.searchParams.set("next", pathname + search);
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/login", "/register", "/dashboard/:path*", "/channels/:path*", "/compare/:path*", "/ideas/:path*",
    "/weekly/:path*", "/images/:path*", "/posts/:path*", "/keys/:path*"],
};
