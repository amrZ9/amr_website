"use client";

import React, { useState } from "react";
import Link from "next/link";

const ENDPOINT =
  process.env.NEXT_PUBLIC_SUBSCRIBE_URL ||
  "https://automation-umber-two.vercel.app/api/telegram?action=subscribe";

type State = "idle" | "sending" | "done" | "error";

export function NewsletterBox({ source }: { source: string }) {
  const [state, setState] = useState<State>("idle");
  const [message, setMessage] = useState("");

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setState("sending");
    setMessage("");
    try {
      const response = await fetch(ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: String(form.get("email") || ""),
          website: String(form.get("website") || ""),
          source,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || !data.ok) {
        throw new Error(data.error || "Something went wrong. Please try again.");
      }
      setState("done");
      setMessage("You're in. New essays will land in your inbox.");
    } catch (error) {
      setState("error");
      setMessage(error instanceof Error ? error.message : "Something went wrong. Please try again.");
    }
  }

  return (
    <section className="blog-newsletter" aria-labelledby="newsletter-title">
      <h2 id="newsletter-title">Get new essays in your inbox</h2>
      <p>Honest takes on films, football, games, tech and whatever else is worth an opinion. No spam, unsubscribe anytime.</p>
      {state === "done" ? (
        <p className="blog-newsletter-note" role="status">{message}</p>
      ) : (
        <form className="blog-newsletter-form" onSubmit={onSubmit}>
          <label htmlFor="newsletter-email" className="sr-only">
            Email address
          </label>
          <input
            id="newsletter-email"
            name="email"
            type="email"
            required
            autoComplete="email"
            placeholder="you@example.com"
          />
          <div className="blog-newsletter-hp" aria-hidden="true">
            <label htmlFor="newsletter-website">Website</label>
            <input id="newsletter-website" name="website" type="text" tabIndex={-1} autoComplete="off" />
          </div>
          <button type="submit" disabled={state === "sending"}>
            {state === "sending" ? "Subscribing…" : "Subscribe"}
          </button>
        </form>
      )}
      {state === "error" && (
        <p className="blog-newsletter-note" data-state="error" role="alert">
          {message}
        </p>
      )}
      {state !== "done" && (
        <p className="blog-newsletter-note">
          Your email is only used to send new posts. <Link href="/privacy">Privacy</Link>
        </p>
      )}
    </section>
  );
}
