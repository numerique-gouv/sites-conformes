/**
 * Measures the blocks of a page and the space between them, without changing anything on it.
 * Used by block-spacing.spec.ts.
 *
 * The space is measured between what is *visible*: the text, the images, and the boxes with a
 * background or a border. The result therefore doesn't depend on how the space is made (margin,
 * padding, gap…) nor on the wrappers.
 *
 * Playwright sends this function alone to the browser: everything has to stay inside it.
 */
export function measurePage(doc = document) {
  const view = doc.defaultView;
  const styleOf = (el, pseudo) => view.getComputedStyle(el, pseudo);
  const px = (value) => parseFloat(value) || 0;
  const round = (value) => Math.round(value * 2) / 2;

  // 24 px (3w) is the space the DSFR leaves under a paragraph
  const MIN_GAP = 24;

  /* Blocks */

  const ownName = (el) => {
    for (const name of el.classList) {
      const match = name.match(/^(?:cmsfr-)?block-(.+)/);
      if (match) return match[1];
    }
    return null;
  };
  // "imageandtext" and "image-and-text" are two wrappers of the same block
  const normalize = (name) => name.replace(/and|[-_]/g, "");

  const main = doc.querySelector("main") ?? doc.body;
  const blocks = [...main.querySelectorAll("[class*='block-']")].filter((el) => {
    const name = ownName(el);
    const parent = el.parentElement.closest("[class*='block-']");
    const parentName = parent && main.contains(parent) && ownName(parent);
    return name && !(parentName && normalize(parentName) === normalize(name));
  });
  const numbers = new Map(blocks.map((el, i) => [el, i + 1]));

  const nameOf = (el) => {
    if (numbers.has(el)) return ownName(el);
    if (el.querySelector("h1, .fr-breadcrumb")) return "titre de la page";
    return `<${el.localName}>`;
  };
  const isText = (el) => ["paragraph", "text", "<p>", "<h2>", "<h3>", "<ul>"].includes(nameOf(el));

  /* Visible part of an element */

  const alpha = (color) => {
    if (color === "transparent") return 0;
    const parts = color.match(/[\d.]+/g) ?? [];
    return parts.length > 3 ? Number(parts[3]) : 1;
  };

  const backdrop = (el) => {
    for (; el; el = el.parentElement) {
      const color = styleOf(el).backgroundColor;
      if (alpha(color)) return color;
    }
    return "rgb(255, 255, 255)";
  };

  const hasPaint = (style, behind) =>
    (alpha(style.backgroundColor) > 0 && style.backgroundColor !== behind) ||
    style.backgroundImage !== "none" ||
    style.boxShadow !== "none" ||
    ["Top", "Right", "Bottom", "Left"].some(
      (side) => px(style[`border${side}Width`]) > 0 && alpha(style[`border${side}Color`]) > 0,
    );

  const isPainted = (el) => {
    const style = styleOf(el);
    // Underlined links are drawn with a background image: their text is measured instead
    if (style.display.startsWith("inline") && style.display !== "inline-flex") return false;
    return hasPaint(style, backdrop(el.parentElement));
  };

  const isVisible = (el) => {
    const { width, height } = el.getBoundingClientRect();
    return width > 1 && height > 1 && el.checkVisibility({ visibilityProperty: true, opacityProperty: true });
  };

  // The DSFR draws some borders, lines and icons with absolutely positioned pseudo-elements
  const pseudoExtents = (el) =>
    ["::before", "::after"].flatMap((name) => {
      const pseudo = styleOf(el, name);
      const height = px(pseudo.height);
      if (pseudo.content === "none" || pseudo.position !== "absolute" || !height) return [];
      if (!hasPaint(pseudo, backdrop(el))) return [];
      let parent = el;
      while (styleOf(parent).position === "static" && parent.parentElement) parent = parent.parentElement;
      const top = parent.getBoundingClientRect().top + px(styleOf(parent).borderTopWidth) + px(pseudo.top);
      return [{ top, bottom: top + height }];
    });

  // Box of the lines of text: the one of the closest block, without its padding
  const textExtent = (node) => {
    let el = node.parentElement;
    while (styleOf(el).display === "inline" && el.parentElement) el = el.parentElement;
    if (!isVisible(el) || !isVisible(node.parentElement)) return null;
    const style = styleOf(el);
    const box = el.getBoundingClientRect();
    return {
      top: box.top + px(style.borderTopWidth) + px(style.paddingTop),
      bottom: box.bottom - px(style.borderBottomWidth) - px(style.paddingBottom),
    };
  };

  const visibleExtent = (root, includeRoot = true) => {
    const extents = [];
    const { SHOW_ELEMENT, SHOW_TEXT } = view.NodeFilter;
    const walker = doc.createTreeWalker(root, SHOW_ELEMENT | SHOW_TEXT);
    for (let node = root; node; node = walker.nextNode()) {
      if (node.nodeType === 3) {
        const extent = node.data.trim() && textExtent(node);
        if (extent) extents.push(extent);
      } else if ((includeRoot || node !== root) && isVisible(node)) {
        if (node.matches("img, svg, iframe, video, hr") || isPainted(node)) extents.push(node.getBoundingClientRect());
        extents.push(...pseudoExtents(node));
      }
    }
    if (!extents.length) return null;
    return {
      top: Math.min(...extents.map(({ top }) => top)),
      bottom: Math.max(...extents.map(({ bottom }) => bottom)),
    };
  };

  /* Margins */

  // Margins of an element and of its first (or last) descendants, which all touch each other
  const edgeMargins = (el, side) => {
    const margins = [];
    while (el) {
      const style = styleOf(el);
      margins.push(px(style[`margin${side}`]));
      const opened =
        style.display === "block" &&
        style.overflowY === "visible" &&
        !px(style[`padding${side}`]) &&
        !px(style[`border${side}Width`]);
      if (!opened) break;
      const children = [...el.childNodes].filter(
        (node) =>
          (node.nodeType === 3 && node.data.trim()) ||
          (node.nodeType === 1 &&
            styleOf(node).display !== "none" &&
            !["absolute", "fixed"].includes(styleOf(node).position)),
      );
      const child = side === "Top" ? children[0] : children.at(-1);
      if (child?.nodeType !== 1 || styleOf(child).display.startsWith("inline")) break;
      el = child;
    }
    return margins;
  };

  const merge = (margins) => Math.max(0, ...margins) + Math.min(0, ...margins);

  // Space added by margins coming from inside the blocks. Between two blocks, the larger of
  // their own margins is expected (see style.css), whatever they contain.
  const leakedSpace = (previous, next) => {
    if (styleOf(previous.parentElement).display !== "block") return 0;
    // The title of the page is not a block: its margin is expected
    if (nameOf(previous) === "titre de la page") return 0;
    const bottom = edgeMargins(previous, "Bottom");
    const top = edgeMargins(next, "Top");
    return round(merge([...bottom, ...top]) - merge([bottom[0], top[0]]));
  };

  /* Spaces between the blocks: in each parent of blocks, between the successive children */

  const signature = (el) =>
    [el, ...el.querySelectorAll("*")].map((child) => `${child.localName}.${child.getAttribute("class")}`).join() +
    el.getAttribute("style");

  const gaps = [];
  for (const parent of new Set(blocks.map((el) => el.parentElement))) {
    const box = parent.getBoundingClientRect();
    let previous = null;
    let textBefore = null;
    for (const el of parent.children) {
      const extent = visibleExtent(el);
      // Nothing to see, such as an anchor: the space is the one between its neighbours
      if (!extent) continue;
      // Side by side
      if (previous && el.getBoundingClientRect().top < previous.el.getBoundingClientRect().bottom - 1) continue;
      if (previous) {
        const gap = {
          from: nameOf(previous.el),
          to: nameOf(el),
          fromNumber: numbers.get(previous.el) ?? null,
          toNumber: numbers.get(el) ?? null,
          size: round(extent.top - previous.extent.bottom),
          leaked: leakedSpace(previous.el, el),
          anomalies: [],
          top: previous.extent.bottom + view.scrollY,
          left: box.left + view.scrollX,
          width: box.width,
        };
        gaps.push(gap);
        if (gap.size < MIN_GAP) gap.anomalies.push("serré");
        // The margins of a separator are chosen by the editors, on the line it contains
        if (gap.leaked && ![previous.el, el].some((item) => nameOf(item) === "separator"))
          gap.anomalies.push(`marge interne (${gap.leaked > 0 ? "+" : ""}${gap.leaked})`);
        if (isText(previous.el) && !isText(el)) textBefore = { el, size: gap.size };
        else if (isText(el) && !isText(previous.el)) {
          if (
            textBefore &&
            textBefore.size !== gap.size &&
            (textBefore.el === previous.el || signature(textBefore.el) === signature(previous.el))
          )
            gap.anomalies.push(`asymétrique (${textBefore.size} avant)`);
          textBefore = null;
        }
      }
      previous = { el, extent };
    }
  }

  return {
    blocks: blocks.map((el) => {
      const box = el.getBoundingClientRect();
      const inner = isPainted(el) ? visibleExtent(el, false) : null;
      return {
        number: numbers.get(el),
        name: ownName(el),
        classes: [...el.classList],
        top: box.top + view.scrollY,
        left: box.left + view.scrollX,
        width: box.width,
        height: box.height,
        visible: isVisible(el),
        // Inner space of the blocks with a background
        padding: inner && { top: round(inner.top - box.top), bottom: round(box.bottom - inner.bottom) },
      };
    }),
    gaps,
  };
}
