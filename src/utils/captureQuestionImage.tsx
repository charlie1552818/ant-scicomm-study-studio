import { createRoot } from 'react-dom/client';
import { domToBlob } from 'modern-screenshot';
import type { StudyQuestion } from '../types/study';
import { RichMathMarkdown } from '../components/RichMathMarkdown';

export interface SnapshotOptionItem {
  displayKey: string;
  originalKey: string;
  text: string;
}

export interface QuestionSnapshotPayload {
  question: StudyQuestion;
  options: SnapshotOptionItem[];
  selectedOriginalKeys: string[];
  draftText: string;
  paperLabel?: string;
  positionLabel?: string;
  roundLabel?: string;
  orderLabel?: string;
}

let cachedPageFontsCssPromise: Promise<string> | null = null;

async function fetchAsDataUrl(url: string): Promise<string | null> {
  try {
    const res = await fetch(url, { cache: 'force-cache' });
    if (!res.ok) return null;
    const buf = await res.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let binary = '';
    const chunk = 0x8000;
    for (let i = 0; i < bytes.length; i += chunk) {
      binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
    }
    const mime = /\.woff2(\?|$)/i.test(url)
      ? 'font/woff2'
      : /\.woff(\?|$)/i.test(url)
        ? 'font/woff'
        : 'font/ttf';
    return `data:${mime};base64,${btoa(binary)}`;
  } catch {
    return null;
  }
}

function getCachedPageFontCss(): Promise<string> {
  if (cachedPageFontsCssPromise) return cachedPageFontsCssPromise;
  cachedPageFontsCssPromise = (async () => {
    const rules: Array<{
      family: string;
      weight: string;
      style: string;
      url: string;
      format: string;
      unicodeRange: string;
    }> = [];
    const seen = new Set<string>();

    for (const sheet of Array.from(document.styleSheets)) {
      let cssRules: CSSRuleList;
      try {
        cssRules = sheet.cssRules;
      } catch {
        continue;
      }
      const baseHref = sheet.href || window.location.href;
      for (const rule of Array.from(cssRules)) {
        if (rule.type !== CSSRule.FONT_FACE_RULE) continue;
        const ff = rule as CSSFontFaceRule;
        const family = ff.style.getPropertyValue('font-family').trim();
        if (!/(KaTeX_|JetBrains Mono|PingFang Web)/i.test(family)) continue;
        const weight = ff.style.getPropertyValue('font-weight').trim() || '400';
        const style = ff.style.getPropertyValue('font-style').trim() || 'normal';
        const unicodeRange = ff.style.getPropertyValue('unicode-range').trim();
        const src = ff.style.getPropertyValue('src');

        const dataMatch = src.match(/url\(["']?(data:font\/[^"')]+)["']?\)/i);
        if (dataMatch) {
          const key = `${family}|${weight}|${style}|${unicodeRange}|data`;
          if (seen.has(key)) continue;
          seen.add(key);
          rules.push({
            family,
            weight,
            style,
            url: dataMatch[1],
            format: /woff2/i.test(dataMatch[1]) ? 'woff2' : 'woff',
            unicodeRange,
          });
          continue;
        }

        const woff2Match = src.match(/url\(["']?([^"')]+?\.woff2[^"')]*?)["']?\)/i);
        const woffMatch = src.match(/url\(["']?([^"')]+?\.woff(?!2)[^"')]*?)["']?\)/i);
        const ttfMatch = src.match(/url\(["']?([^"')]+?\.ttf[^"')]*?)["']?\)/i);
        const picked = woff2Match || woffMatch || ttfMatch;
        if (!picked) continue;

        let absUrl: string;
        try {
          absUrl = new URL(picked[1], baseHref).href;
        } catch {
          continue;
        }
        const key = `${family}|${weight}|${style}|${unicodeRange}|${absUrl}`;
        if (seen.has(key)) continue;
        seen.add(key);
        rules.push({
          family,
          weight,
          style,
          url: absUrl,
          format: woff2Match ? 'woff2' : woffMatch ? 'woff' : 'truetype',
          unicodeRange,
        });
      }
    }

    const built = await Promise.all(
      rules.map(async (r) => {
        const dataUrl = r.url.startsWith('data:') ? r.url : await fetchAsDataUrl(r.url);
        if (!dataUrl) return '';
        const ur = r.unicodeRange ? ` unicode-range: ${r.unicodeRange};` : '';
        return `@font-face { font-family: ${r.family}; font-style: ${r.style}; font-weight: ${r.weight};${ur} src: url("${dataUrl}") format("${r.format}"); }`;
      }),
    );
    return built.filter(Boolean).join('\n');
  })();
  return cachedPageFontsCssPromise;
}

function QuestionSnapshotCard({
  question,
  options,
  selectedOriginalKeys,
  draftText,
  paperLabel,
  positionLabel,
  roundLabel,
  orderLabel,
}: QuestionSnapshotPayload) {
  const isObj = options.length > 0;
  const pickedDisplayKeys = options
    .filter((o) => selectedOriginalKeys.includes(o.originalKey))
    .map((o) => o.displayKey);

  return (
    <div className="q-shot-sheet">
      <article className="q-shot-card">
        <div className="q-shot-card__eyebrow">
          <span className="q-shot-card__paper">{paperLabel || question.paperCode}</span>
          <span className="q-shot-card__brand">行动者网络</span>
        </div>

        <header className="q-shot-card__top">
          <div className="q-card__badges">
            <span className="q-id mono">{question.id}</span>
            <span className={`type-badge type-badge--${question.type}`}>
              {question.type}
            </span>
            <span className="meta-chip">{question.moduleTag}</span>
            <span className="meta-chip mono">{question.sectionTag}</span>
            <span className={`diff-badge diff-badge--${question.difficulty}`}>
              {question.difficulty}
            </span>
          </div>
        </header>

        <div className="q-shot-card__stem-box">
          {(positionLabel || roundLabel || orderLabel) && (
            <div className="q-shot-card__stem-meta">
              <div className="q-card__badges">
                {positionLabel && <span className="stem-pill mono">{positionLabel}</span>}
                {roundLabel && <span className="meta-chip mono">{roundLabel}</span>}
                {orderLabel && <span className="meta-chip">{orderLabel}</span>}
              </div>
            </div>
          )}

          <div className="q-shot-card__title">{question.title}</div>
          <div className="q-shot-card__stem">
            <RichMathMarkdown content={question.stemMarkdown} />
          </div>

          {question.stemImages && question.stemImages.length > 0 && (
            <div className="q-shot-card__stimuli">
              {question.stemImages.map((simg, idx) => (
                <figure key={idx} className="q-shot-stimulus">
                  <img
                    src={simg.imageUrl}
                    alt={simg.caption}
                    className="q-shot-stimulus__img"
                  />
                  <figcaption className="q-shot-stimulus__cap">{simg.caption}</figcaption>
                </figure>
              ))}
            </div>
          )}

          {(question.jumpBack || question.sentenceId) && (
            <div className="q-shot-card__loc-row">
              {question.jumpBack && (
                <span className="q-shot-card__loc">{question.jumpBack.label}</span>
              )}
              {question.sentenceId && (
                <span className="meta-chip mono">逐句定位 {question.sentenceId}</span>
              )}
            </div>
          )}
        </div>

        {isObj && (
          <div className="q-shot-card__options">
            {options.map((opt) => {
              const picked = selectedOriginalKeys.includes(opt.originalKey);
              return (
                <div
                  key={`${question.id}-${opt.originalKey}-${opt.displayKey}`}
                  className={picked ? 'q-shot-opt q-shot-opt--picked' : 'q-shot-opt'}
                >
                  <span className="q-shot-opt__bubble mono">{opt.displayKey}</span>
                  <span className="q-shot-opt__text">
                    <RichMathMarkdown content={opt.text} inline />
                  </span>
                  {picked && <span className="q-shot-opt__tag">我的选择</span>}
                </div>
              );
            })}
          </div>
        )}

        <div className="q-shot-card__answer">
          <div className="q-shot-card__answer-head">我的作答</div>
          {isObj ? (
            pickedDisplayKeys.length > 0 ? (
              <div className="q-shot-card__answer-val mono">
                已选：{pickedDisplayKeys.join('、')}
              </div>
            ) : (
              <div className="q-shot-card__answer-empty">尚未选择选项</div>
            )
          ) : draftText.trim().length > 0 ? (
            <div className="q-shot-card__draft">{draftText}</div>
          ) : (
            <div className="q-shot-card__answer-empty">尚未填写作答内容</div>
          )}
        </div>
      </article>
    </div>
  );
}

function nextFrame(): Promise<void> {
  return new Promise((resolve) => {
    window.requestAnimationFrame(() => resolve());
  });
}

async function waitForImages(container: HTMLElement): Promise<void> {
  const imgs = Array.from(container.querySelectorAll('img'));
  await Promise.all(
    imgs.map(
      (img) =>
        new Promise<void>((resolve) => {
          if (img.complete && img.naturalWidth > 0) {
            if (typeof img.decode === 'function') {
              img.decode().catch(() => undefined).finally(() => resolve());
            } else {
              resolve();
            }
            return;
          }
          const done = () => resolve();
          img.addEventListener('load', done, { once: true });
          img.addEventListener('error', done, { once: true });
          window.setTimeout(done, 4000);
        }),
    ),
  );
}

export async function renderQuestionToPngBlob(
  payload: QuestionSnapshotPayload,
): Promise<Blob> {
  const mount = document.createElement('div');
  mount.className = 'q-shot-mount';
  mount.setAttribute('aria-hidden', 'true');
  document.body.appendChild(mount);

  const root = createRoot(mount);
  try {
    root.render(<QuestionSnapshotCard {...payload} />);
    await nextFrame();
    await nextFrame();

    const sheet = mount.firstElementChild as HTMLElement | null;
    if (!sheet) {
      throw new Error('题图容器尚未完成挂载');
    }

    await waitForImages(sheet);
    await nextFrame();

    const pageFontCss = await getCachedPageFontCss();
    const bgColor = window.getComputedStyle(sheet).backgroundColor || '#FAF6EC';

    const blob = await domToBlob(sheet, {
      scale: 2,
      type: 'image/png',
      backgroundColor: bgColor,
      font: pageFontCss ? { cssText: pageFontCss } : false,
      timeout: 15000,
    });

    if (!blob || blob.size === 0) {
      throw new Error('题图生成结果为空');
    }
    return blob;
  } finally {
    root.unmount();
    mount.remove();
  }
}

function triggerPngDownload(questionId: string, blob: Blob): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${questionId}-题目与作答.png`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1500);
}

export async function copyQuestionImageToClipboard(
  payload: QuestionSnapshotPayload,
): Promise<'copied' | 'downloaded'> {
  const blobPromise = renderQuestionToPngBlob(payload);

  if (
    typeof navigator !== 'undefined' &&
    navigator.clipboard &&
    typeof navigator.clipboard.write === 'function' &&
    typeof ClipboardItem !== 'undefined'
  ) {
    try {
      await navigator.clipboard.write([
        new ClipboardItem({ 'image/png': blobPromise }),
      ]);
      return 'copied';
    } catch {
      const blob = await blobPromise;
      try {
        await navigator.clipboard.write([
          new ClipboardItem({ 'image/png': blob }),
        ]);
        return 'copied';
      } catch {
        triggerPngDownload(payload.question.id, blob);
        return 'downloaded';
      }
    }
  }

  const blob = await blobPromise;
  triggerPngDownload(payload.question.id, blob);
  return 'downloaded';
}

export async function downloadQuestionImage(
  payload: QuestionSnapshotPayload,
): Promise<void> {
  const blob = await renderQuestionToPngBlob(payload);
  triggerPngDownload(payload.question.id, blob);
}
