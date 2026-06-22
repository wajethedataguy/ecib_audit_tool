const api = {
  async call(name, ...args) {
    if (!window.pywebview || !window.pywebview.api) {
      throw new Error("PyWebView API is not ready.");
    }
    return window.pywebview.api[name](...args);
  }
};
