import {createPlanExplorer} from './plan-explorer.js';
import {prepareSheets} from './plan-data.mjs';

export {createPlanExplorer, prepareSheets};

/** An external JSON document and an inline JSON block share one rendering path. */
export class HomeLayout extends HTMLElement {
  static observedAttributes = ['src'];
  #request;
  #viewer;
  #mount = document.createElement('div');

  connectedCallback() {
    this.append(this.#mount);
    this.reload();
  }

  disconnectedCallback() {
    this.#request?.abort();
    this.#viewer?.destroy();
    this.#viewer = null;
  }

  attributeChangedCallback() {
    if (this.isConnected) this.reload();
  }

  async reload() {
    this.#request?.abort();
    const request = this.#request = new AbortController();
    this.setAttribute('aria-busy', 'true');
    try {
      const url = this.getAttribute('src');
      const response = url ? await fetch(url, {signal: request.signal}) : null;
      if (response && !response.ok) throw new Error(`Drawing request returned HTTP ${response.status}`);
      const data = response ? await response.json() : JSON.parse(this.querySelector('[data-plan-data]').textContent);
      if (request.signal.aborted) return;
      const sheets = prepareSheets(data, response?.url || this.baseURI);
      this.#viewer?.destroy();
      this.#mount.replaceChildren();
      this.#viewer = createPlanExplorer(this.#mount, sheets);
      this.dispatchEvent(new CustomEvent('home-layout-ready', {bubbles: true, detail: {sheets}}));
    } catch (error) {
      if (request.signal.aborted) return;
      const notice = document.createElement('p');
      notice.setAttribute('role', 'alert');
      notice.textContent = this.getAttribute('error-label') || 'The floor plan could not load. ';
      const retry = document.createElement('button');
      retry.type = 'button';
      retry.textContent = this.getAttribute('retry-label') || 'Try again';
      retry.onclick = () => this.reload();
      notice.append(retry);
      this.#viewer?.destroy();
      this.#viewer = null;
      this.#mount.replaceChildren(notice);
      this.dispatchEvent(new CustomEvent('home-layout-error', {bubbles: true, detail: {error}}));
    } finally {
      if (!request.signal.aborted) this.removeAttribute('aria-busy');
    }
  }

  selectSheet(index) { this.#viewer?.selectSheet(index); }
  selectDetail(index) { this.#viewer?.selectDetail(index); }
  fit() { this.#viewer?.fit(); }
}

if (!customElements.get('home-layout')) customElements.define('home-layout', HomeLayout);
