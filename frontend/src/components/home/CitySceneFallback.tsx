export function CitySceneFallback() {
  return (
    <div
      className="relative flex h-full min-h-[280px] w-full items-center justify-center sm:min-h-[360px] lg:min-h-[440px]"
      role="img"
      aria-label="Illustrative isometric urban transit network diagram"
    >
      <svg
        viewBox="0 0 520 380"
        className="h-auto w-full max-w-[520px]"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Isometric ground grid */}
        <g stroke="#E2E8F0" strokeWidth="1">
          <path d="M60 220L260 110L460 220L260 330L60 220Z" fill="#F1F5F9" />
          <path d="M110 247L310 137" />
          <path d="M160 275L360 165" />
          <path d="M210 302L410 192" />
          <path d="M110 192L310 302" />
          <path d="M160 165L360 275" />
          <path d="M210 137L410 247" />
        </g>

        {/* Minimal isometric city blocks */}
        <g>
          <path d="M185 170L215 153L245 170L215 187Z" fill="#FFFFFF" stroke="#CBD5E1" />
          <path d="M185 170V130L215 113V153Z" fill="#E2E8F0" />
          <path d="M215 113L245 130V170L215 153Z" fill="#CBD5E1" />
          <path d="M185 130L215 113L245 130L215 147Z" fill="#FFFFFF" />

          <path d="M275 190V125L305 108V173Z" fill="#1E3A5F" />
          <path d="M305 108L335 125V190L305 173Z" fill="#102A43" />
          <path d="M275 125L305 108L335 125L305 142Z" fill="#334E68" />

          <path d="M225 235V195L250 181V221Z" fill="#E2E8F0" />
          <path d="M250 181L275 195V235L250 221Z" fill="#CBD5E1" />
          <path d="M225 195L250 181L275 195L250 209Z" fill="#FFFFFF" />
        </g>

        {/* Connectivity corridors */}
        <path
          d="M112 224C165 200 205 245 262 212C312 184 352 190 402 166"
          stroke="#102A43"
          strokeWidth="4"
          strokeLinecap="round"
        />
        <path
          d="M148 258C200 264 236 226 262 212C298 192 332 232 384 214"
          stroke="#06B6D4"
          strokeWidth="3"
          strokeLinecap="round"
          strokeDasharray="6 6"
        />
        <path
          d="M174 176C215 154 242 196 262 212"
          stroke="#6D28D9"
          strokeWidth="3"
          strokeLinecap="round"
        />

        {/* Origin, Transfer & Destination Nodes */}
        <circle cx="112" cy="224" r="10" fill="#E0F2FE" stroke="#102A43" strokeWidth="2.5" />
        <circle cx="112" cy="224" r="4" fill="#102A43" />

        <circle cx="262" cy="212" r="9" fill="#FFFFFF" stroke="#06B6D4" strokeWidth="3" />

        <circle cx="402" cy="166" r="11" fill="#F5F3FF" stroke="#6D28D9" strokeWidth="2.5" />
        <circle cx="402" cy="166" r="4.5" fill="#6D28D9" />
      </svg>
    </div>
  )
}
