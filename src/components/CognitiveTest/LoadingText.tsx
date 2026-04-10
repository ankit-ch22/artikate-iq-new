// TypewriterRotator.jsx
import { useEffect, useState } from "react";

export default function TypewriterRotator({
  phrases = [
    "Generating your cognitive profile",
    "Analysing your brain",
    "Crunching your results"
  ],
  typingSpeed = 60,     // ms per char while typing
  deletingSpeed = 40,   // ms per char while deleting
  pauseMs = 900,        // pause at full word
  className = ""
}) {
  const [index, setIndex] = useState(0);       // which phrase
  const [subIndex, setSubIndex] = useState(0); // how many chars to show
  const [isDeleting, setIsDeleting] = useState(false);

  useEffect(() => {
    const current = phrases[index];
    let timeout = typingSpeed;

    if (!isDeleting && subIndex === current.length) {
      timeout = pauseMs;              // pause when word complete
      setTimeout(() => setIsDeleting(true), timeout);
      return;                         // prevent immediate next tick
    }

    if (isDeleting && subIndex === 0) {
      setIsDeleting(false);
      setIndex((i) => (i + 1) % phrases.length);
      timeout = 300;                  // tiny pause before next word
    } else {
      timeout = isDeleting ? deletingSpeed : typingSpeed;
    }

    const t = setTimeout(() => {
      setSubIndex((s) => s + (isDeleting ? -1 : 1));
    }, timeout);

    return () => clearTimeout(t);
  }, [subIndex, isDeleting, index, phrases, typingSpeed, deletingSpeed, pauseMs]);

  // Reset subIndex when phrase changes
  useEffect(() => {
    setSubIndex(0);
  }, [index]);

  return (
    <p
      className={` text-shadow-2xs text-lg font-medium mt-2 inline-flex items-center gap-2 ${className}`}
      aria-live="polite"
      aria-atomic="true"
    >
      {/* Place your existing spinner right before this text if you want */}
      <span className="typewriter-text">{phrases[index].slice(0, subIndex)}</span>
      <span className="typewriter-caret" aria-hidden="true" />
    </p>
  );
}
