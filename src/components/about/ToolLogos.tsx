import React from "react";

export type ToolKey =
  | "chatgpt"
  | "claude"
  | "claude-code"
  | "antigravity"
  | "gemini"
  | "ga4"
  | "meta-ads"
  | "google-ads"
  | "notion"
  | "canva"
  | "ms-office"
  | "app-store-connect"
  | "play-console"
  | "vercel"
  | "netlify";

export function ToolLogo({
  tool,
  className,
}: {
  tool: ToolKey;
  className?: string;
}) {
  switch (tool) {
    case "chatgpt":
      // OpenAI / ChatGPT hexagonal blossom mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="currentColor"
          aria-hidden="true"
        >
          <path d="M22.282 9.821a5.985 5.985 0 0 0-.516-4.91 6.046 6.046 0 0 0-6.51-2.9A6.065 6.065 0 0 0 4.981 4.18a5.985 5.985 0 0 0-3.998 2.9 6.046 6.046 0 0 0 .743 7.097 5.98 5.98 0 0 0 .51 4.911 6.051 6.051 0 0 0 6.515 2.9A5.985 5.985 0 0 0 13.26 24a6.056 6.056 0 0 0 5.772-4.206 5.99 5.99 0 0 0 3.997-2.9 6.056 6.056 0 0 0-.747-7.073zM13.26 22.43a4.476 4.476 0 0 1-2.876-1.04l.141-.081 4.779-2.758a.795.795 0 0 0 .392-.681v-6.737l2.02 1.168a.071.071 0 0 1 .038.052v5.583a4.504 4.504 0 0 1-4.494 4.494zM3.6 18.304a4.47 4.47 0 0 1-.535-3.014l.142.085 4.783 2.759a.771.771 0 0 0 .78 0l5.843-3.369v2.332a.08.08 0 0 1-.033.062L9.74 19.95a4.5 4.5 0 0 1-6.14-1.646zM2.34 7.896a4.485 4.485 0 0 1 2.366-1.973V11.6a.766.766 0 0 0 .388.676l5.815 3.355-2.02 1.168a.076.076 0 0 1-.071 0l-4.83-2.786A4.504 4.504 0 0 1 2.34 7.896zm16.597 3.855-5.833-3.387L15.119 7.2a.076.076 0 0 1 .071 0l4.83 2.791a4.494 4.494 0 0 1-.676 8.105v-5.678a.79.79 0 0 0-.407-.667zm2.01-3.023-.141-.085-4.774-2.782a.776.776 0 0 0-.785 0L9.409 9.23V6.897a.066.066 0 0 1 .028-.061l4.83-2.787a4.5 4.5 0 0 1 6.68 4.66zm-12.64 4.135-2.02-1.164a.08.08 0 0 1-.038-.057V6.075a4.5 4.5 0 0 1 7.375-3.453l-.142.08L8.704 5.46a.795.795 0 0 0-.393.681zm1.097-2.365 2.602-1.5 2.607 1.5v2.999l-2.597 1.5-2.607-1.5z" />
        </svg>
      );

    case "claude":
      // Anthropic Claude starburst mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M12 2.2v6.6M12 15.2v6.6M2.2 12h6.6M15.2 12h6.6M5.07 5.07l4.67 4.67M14.26 14.26l4.67 4.67M18.93 5.07l-4.67 4.67M9.74 14.26l-4.67 4.67"
            stroke="#D97757"
            strokeWidth="2.1"
            strokeLinecap="round"
          />
          <circle cx="12" cy="12" r="2.2" fill="#D97757" />
        </svg>
      );

    case "claude-code":
      // Claude Code terminal + spark mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <rect
            x="2.25"
            y="3.5"
            width="19.5"
            height="17"
            rx="3.5"
            stroke="#D97757"
            strokeWidth="1.8"
          />
          <path
            d="M7 9.5 10.25 12 7 14.5"
            stroke="#D97757"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M12.5 14.5h4.5"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          />
        </svg>
      );

    case "gemini":
      // Google Gemini four-point star
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="gemini-grad" x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#4285F4" />
              <stop offset="55%" stopColor="#9B72CB" />
              <stop offset="100%" stopColor="#D96570" />
            </linearGradient>
          </defs>
          <path
            d="M12 2C12 7.52 7.52 12 2 12c5.52 0 10 4.48 10 10 0-5.52 4.48-10 10-10-5.52 0-10-4.48-10-10Z"
            fill="url(#gemini-grad)"
          />
        </svg>
      );

    case "ga4":
      // Google Analytics 4 bars + dot
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <rect x="16.2" y="3" width="4.3" height="18" rx="2.15" fill="#F9AB00" />
          <rect x="9.85" y="9.5" width="4.3" height="11.5" rx="2.15" fill="#E37400" />
          <circle cx="5.65" cy="18.85" r="2.15" fill="#E37400" />
        </svg>
      );

    case "meta-ads":
      // Meta infinity loop mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M4.2 15.8C2.8 14.3 2.5 11.4 3.8 9.1c1.1-1.9 2.7-2.9 4.3-2.9 2 0 3.3 1.4 4.8 3.9l.5.9c1.3 2.1 2.2 3.1 3.4 3.1 1.3 0 2.3-1.1 2.6-2.8.3-1.7-.3-3.5-1.5-4.3-1.1-.8-2.4-.5-3.6.7-.5.5-1 1.2-1.5 2"
            stroke="#0081FB"
            strokeWidth="2.1"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M19.8 8.2c1.4 1.5 1.7 4.4.4 6.7-1.1 1.9-2.7 2.9-4.3 2.9-2 0-3.3-1.4-4.8-3.9l-.5-.9c-1.3-2.1-2.2-3.1-3.4-3.1-1.3 0-2.3 1.1-2.6 2.8-.3 1.7.3 3.5 1.5 4.3 1.1.8 2.4.5 3.6-.7.5-.5 1-1.2 1.5-2"
            stroke="#0064E0"
            strokeWidth="2.1"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case "google-ads":
      // Google Ads triangle / ribbon mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M14.3 4.1 6.7 17.3a2.3 2.3 0 1 0 4 2.3l7.6-13.2a2.3 2.3 0 0 0-4-2.3Z"
            fill="#FBBC04"
          />
          <path
            d="M14.3 4.1a2.3 2.3 0 0 1 4 0l3.8 6.6 3.8 6.6a2.3 2.3 0 0 1-4 2.3l-7.6-13.2a2.3 2.3 0 0 1 0-2.3Z"
            fill="#4285F4"
            transform="translate(-4.6 0)"
          />
          <circle cx="5.9" cy="18.2" r="2.6" fill="#34A853" />
        </svg>
      );

    case "notion":
      // Notion cube N mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M4.5 5.4c.7.5 1 .5 2.3.4l12.4-.7c.3 0 .1-.3-.1-.3l-2-1.5c-.6-.4-1.3-.9-2.7-.8L2.7 3.4c-.4 0-.5.3-.3.5l2.1 1.5Z"
            fill="currentColor"
            opacity="0.85"
          />
          <rect
            x="4.5"
            y="6.2"
            width="15"
            height="15.2"
            rx="1.8"
            stroke="currentColor"
            strokeWidth="1.7"
          />
          <path
            d="M8.8 17.5V10l5.6 7.5V10"
            stroke="currentColor"
            strokeWidth="1.9"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case "antigravity":
      // Antigravity sleek orbital delta mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M12 3.2 4.5 19.5c1.8-1.4 4.2-2.2 7.5-2.2s5.7.8 7.5 2.2L12 3.2Z"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinejoin="round"
          />
          <circle cx="12" cy="11.5" r="2" fill="currentColor" />
        </svg>
      );

    case "canva":
      // Canva gradient circle with C mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="canva-grad" x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#00C4CC" />
              <stop offset="100%" stopColor="#7D2AE8" />
            </linearGradient>
          </defs>
          <circle cx="12" cy="12" r="10" fill="url(#canva-grad)" />
          <path
            d="M15.4 9.2a4.2 4.2 0 1 0 0 5.6"
            stroke="#FFFFFF"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
        </svg>
      );

    case "ms-office":
      // Microsoft / MS Office 4-pane mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <rect x="3" y="3" width="8.2" height="8.2" rx="1" fill="#F25022" />
          <rect x="12.8" y="3" width="8.2" height="8.2" rx="1" fill="#7FBA00" />
          <rect x="3" y="12.8" width="8.2" height="8.2" rx="1" fill="#00A4EF" />
          <rect x="12.8" y="12.8" width="8.2" height="8.2" rx="1" fill="#FFB900" />
        </svg>
      );

    case "app-store-connect":
      // App Store Connect blue A mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <rect x="2" y="2" width="20" height="20" rx="5" fill="#0D96F6" />
          <path
            d="M12 6.2 7.2 14.5M12 6.2l4.8 8.3M6.2 14.5h11.6M8.2 17.3l-1 1.7M15.8 17.3l1 1.7"
            stroke="#FFFFFF"
            strokeWidth="1.9"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case "netlify":
      // Netlify teal diamond network mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M12 2.4 21.6 12 12 21.6 2.4 12 12 2.4Z"
            fill="#00C7B7"
          />
          <path
            d="M8.5 14.8V9.2l7 5.6V9.2"
            stroke="#0E1E25"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case "play-console":
      // Google Play triangle mark
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path d="M4.5 3.6a1.4 1.4 0 0 0-.5 1.1v14.6a1.4 1.4 0 0 0 .5 1.1l8.3-8.4L4.5 3.6Z" fill="#4285F4" />
          <path d="M15.8 9.1 6.1 3.5a1.5 1.5 0 0 0-1.6.1l8.3 8.4 3-2.9Z" fill="#34A853" />
          <path d="M12.8 12l-8.3 8.4a1.5 1.5 0 0 0 1.6.1l9.7-5.6-3-2.9Z" fill="#EA4335" />
          <path d="M19.7 10.9 15.8 9.1 12.8 12l3 2.9 3.9-2.2a1.3 1.3 0 0 0 0-1.8Z" fill="#FBBC04" />
        </svg>
      );

    case "vercel":
      // Vercel delta triangle
      return (
        <svg
          className={className}
          viewBox="0 0 24 24"
          fill="currentColor"
          aria-hidden="true"
        >
          <path d="M12 3.5 22 20.5H2L12 3.5Z" />
        </svg>
      );
  }
}
