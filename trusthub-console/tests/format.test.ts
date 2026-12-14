import { expect, test } from "vitest";
import { visible } from "../src/lib/utils/format";

test("text that could fool the person who approves is shown", () => {
  expect(visible("Pay $1,000‮000,9‬ to V-88")).toBe("Pay $1,000[U+202E]000,9[U+202C] to V-88");
  expect(visible("a​b\r\u0000﻿\u{E0041}")).toBe("a[U+200B]b[U+000D][U+0000][U+FEFF][U+E0041]");
});

test("ordinary text stays as it is", () => {
  const text = "Überweisung an José: 12 000 €\n\t発注 №5 🙂";
  expect(visible(text)).toBe(text);
});
