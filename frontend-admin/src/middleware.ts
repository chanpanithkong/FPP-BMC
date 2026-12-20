import { NextRequest, NextResponse } from "next/server";

const LOCALES = new Set(["en", "km", "zh"]);

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  if (
    pathname.startsWith("/_next") ||
    pathname.startsWith("/api") ||
    pathname.includes(".")
  ) {
    return NextResponse.next();
  }

  const parts = pathname.split("/");
  const maybeLocale = parts[1];
  if (LOCALES.has(maybeLocale)) {
    const rest = "/" + parts.slice(2).join("/");
    const url = request.nextUrl.clone();
    url.pathname = rest === "/" ? "/" : rest;
    const res = NextResponse.rewrite(url);
    res.cookies.set("kf_admin_locale", maybeLocale, { path: "/", sameSite: "lax" });
    return res;
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
