/**
 * 防抖与节流 —— 纯函数实现，无第三方依赖。
 *
 * 防抖 debounce：事件停止触发 wait 毫秒后才执行（适合：搜索输入、窗口 resize 结束后重算）
 * 节流 throttle：wait 毫秒内最多执行一次（适合：滚动加载、高频点击提交）
 *
 * 记忆口诀：防抖是"等你说完再动手"，节流是"说再多我也按节奏来"。
 */

/**
 * @param {Function} fn 目标函数
 * @param {number} wait 等待毫秒
 * @param {boolean} immediate true 时首次触发立即执行，冷却后才能再次触发
 */
export function debounce(fn, wait = 300, immediate = false) {
  let timer = null;
  return function (...args) {
    if (immediate && !timer) {
      fn.apply(this, args);
    }
    clearTimeout(timer);
    timer = setTimeout(() => {
      timer = null;
      if (!immediate) fn.apply(this, args);
    }, wait);
  };
}

/**
 * @param {Function} fn 目标函数
 * @param {number} wait 间隔毫秒
 */
export function throttle(fn, wait = 300) {
  let lastTime = 0;
  let timer = null;
  return function (...args) {
    const now = Date.now();
    const remaining = wait - (now - lastTime);
    if (remaining <= 0) {
      // 到点，立即执行
      clearTimeout(timer);
      timer = null;
      lastTime = now;
      fn.apply(this, args);
    } else if (!timer) {
      // 没到点，安排一次"收尾"执行，保证最后一次触发不丢
      timer = setTimeout(() => {
        lastTime = Date.now();
        timer = null;
        fn.apply(this, args);
      }, remaining);
    }
  };
}
