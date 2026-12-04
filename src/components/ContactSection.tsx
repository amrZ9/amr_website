"use client";

import React, { useState } from "react";
import { ArrowUpRight, Check, Copy } from "lucide-react";
import { profile } from "@/data/profile";
import { WaveText } from "./WaveText";
import { trackEvent } from "@/lib/analytics";

const FORMSPREE_ENDPOINT =
  process.env.NEXT_PUBLIC_FORMSPREE_ENDPOINT ||
  "https://formspree.io/f/xwlbepok";

export function ContactSection() {
  const [copied, setCopied] = useState(false);
  const [name, setName] = useState("");
  const [senderEmail, setSenderEmail] = useState("");
  const [message, setMessage] = useState("");
  const [gotcha, setGotcha] = useState("");
  const [status, setStatus] = useState<"idle" | "sending" | "sent" | "error">("idle");

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(profile.email);
      setCopied(true);
      trackEvent("email_copy", { location: "contact_section" });
      setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (gotcha) return;

    if (FORMSPREE_ENDPOINT) {
      setStatus("sending");
      try {
        const res = await fetch(FORMSPREE_ENDPOINT, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            name,
            email: senderEmail,
            message,
            _gotcha: gotcha,
          }),
        });
        if (!res.ok) throw new Error("Submission failed");
        trackEvent("contact_form_submit", { form_location: "contact_section", status: "success" });
        setStatus("sent");
        setName("");
        setSenderEmail("");
        setMessage("");
      } catch {
        setStatus("error");
      }
      return;
    }

    trackEvent("contact_form_submit", { form_location: "contact_section", status: "mailto_fallback" });

    const subject = encodeURIComponent(
      `Portfolio Inquiry from ${name || "Visitor"}`
    );
    const body = encodeURIComponent(
      `Name: ${name}\nEmail: ${senderEmail}\n\n${message}`
    );
    window.location.href = `mailto:${profile.email}?subject=${subject}&body=${body}`;
  };

  return (
    <section
      id="contact"
      className="contact-section section-pad"
      data-sc-act="flow"
    >
      <div className="wrap" data-ac-reveal="out">
        <div className="contact-layout">
          <div className="contact-opening">
            <h2>{profile.contactHeading}</h2>
            <p>{profile.contactSubheading}</p>

            <div className="contact-details">
              <div className="email-block">
                <a
                  className="email-link wave-target"
                  href={`mailto:${profile.email}`}
                  onClick={() =>
                    trackEvent("email_click", { location: "contact_section" })
                  }
                >
                  <WaveText text={profile.email} />
                  <ArrowUpRight size={20} aria-hidden="true" />
                </a>
                <button
                  type="button"
                  onClick={handleCopy}
                  aria-label="Copy email address"
                  className="wave-target icon-button copy-email"
                >
                  <span
                    className="wave-icon"
                    aria-hidden="true"
                    style={{ ["--wave-icon-size" as string]: "20px" }}
                  >
                    <span className="wave-icon-track">
                      <span>{copied ? <Check size={18} /> : <Copy size={18} />}</span>
                      <span>{copied ? <Check size={18} /> : <Copy size={18} />}</span>
                    </span>
                  </span>
                </button>
              </div>
              <span className="copy-status" role="status">
                {copied ? "Copied to clipboard" : ""}
              </span>
              {(profile.phone || profile.location) && (
                <p
                  style={{
                    marginTop: "10px",
                    fontSize: "14px",
                    color: "var(--sc-ink-soft)",
                  }}
                >
                  {profile.phone}
                  {profile.phone && profile.location ? " · " : ""}
                  {profile.location}
                </p>
              )}
            </div>

            <div className="social-links">
              {profile.socials.map((s) => (
                <a
                  key={s.name}
                  className="wave-target"
                  href={s.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() =>
                    trackEvent("social_click", {
                      platform: s.name,
                      location: "contact_section",
                    })
                  }
                >
                  <WaveText text={s.name} />
                </a>
              ))}
            </div>
          </div>

          <form className="contact-form" onSubmit={handleSubmit}>
            <input
              type="text"
              name="_gotcha"
              value={gotcha}
              onChange={(e) => setGotcha(e.target.value)}
              tabIndex={-1}
              autoComplete="off"
              aria-hidden="true"
              style={{ position: "absolute", left: "-9999px", opacity: 0, pointerEvents: "none" }}
            />
            <div className="contact-field">
              <label htmlFor="inquiry-name">Your name</label>
              <input
                id="inquiry-name"
                placeholder="What should I call you?"
                autoComplete="name"
                required
                name="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            <div className="contact-field">
              <label htmlFor="inquiry-email">Email address</label>
              <input
                id="inquiry-email"
                type="email"
                placeholder="you@company.com"
                autoComplete="email"
                required
                name="email"
                value={senderEmail}
                onChange={(e) => setSenderEmail(e.target.value)}
              />
            </div>
            <div className="contact-field contact-message">
              <label htmlFor="inquiry-project">What do you have in mind?</label>
              <textarea
                id="inquiry-project"
                name="project"
                placeholder="A little about your opportunity or project…"
                rows={4}
                required
                value={message}
                onChange={(e) => setMessage(e.target.value)}
              />
            </div>
            <div className="contact-submit">
              <button
                className="button draft-button wave-target"
                type="submit"
                disabled={status === "sending"}
              >
                <WaveText
                  text={
                    status === "sending"
                      ? "Sending..."
                      : status === "sent"
                      ? "Message sent ✓"
                      : "Send message"
                  }
                />
                {status === "sent" ? (
                  <Check size={20} aria-hidden="true" />
                ) : (
                  <ArrowUpRight size={22} aria-hidden="true" />
                )}
              </button>
              {status === "sent" && (
                <p
                  role="status"
                  style={{ marginTop: "10px", fontSize: "14px", color: "var(--sc-ink-soft)" }}
                >
                  Thanks for reaching out — I&apos;ll get back to you soon.
                </p>
              )}
              {status === "error" && (
                <p
                  role="alert"
                  style={{ marginTop: "10px", fontSize: "14px", color: "#ef4444" }}
                >
                  Something went wrong. Please email me directly at {profile.email}.
                </p>
              )}
            </div>
          </form>
        </div>
      </div>
    </section>
  );
}
