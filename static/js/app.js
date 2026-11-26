/* 拾光笔记 · 全站交互（原生 JS，无外部依赖） */
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    // 1. 移动端导航
    var navToggle = document.getElementById('navToggle');
    var mainNav = document.getElementById('mainNav');
    if (navToggle && mainNav) {
      navToggle.addEventListener('click', function () {
        mainNav.classList.toggle('open');
      });
    }

    // 2. 顶部栏滚动阴影
    var header = document.getElementById('siteHeader');
    if (header) {
      var onScroll = function () {
        header.style.boxShadow = window.scrollY > 8 ? '0 8px 24px rgba(31,41,37,.06)' : 'none';
      };
      window.addEventListener('scroll', onScroll, { passive: true });
      onScroll();
    }

    // 3. 提示条自动消失
    document.querySelectorAll('.toast').forEach(function (toast) {
      var close = toast.querySelector('.toast-close');
      var dismiss = function () {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(-6px)';
        toast.style.transition = '.25s';
        setTimeout(function () { toast.remove(); }, 260);
      };
      if (close) close.addEventListener('click', dismiss);
      setTimeout(dismiss, 4500);
    });

    // 4. 删除等危险操作的二次确认
    document.querySelectorAll('form[data-confirm]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        if (!window.confirm(form.getAttribute('data-confirm'))) {
          event.preventDefault();
        }
      });
    });

    // 5. 点赞 / 收藏（复用 REST API）
    document.querySelectorAll('[data-react]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (btn.getAttribute('data-login') === '0') {
          window.location.href = '/accounts/login/?next=' + encodeURIComponent(window.location.pathname);
          return;
        }
        var url = btn.getAttribute('data-url');
        btn.disabled = true;
        fetch(url, {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'X-Requested-With': 'XMLHttpRequest' }
        })
          .then(function (res) {
            if (!res.ok) throw new Error('HTTP ' + res.status);
            return res.json();
          })
          .then(function (data) {
            var countEl = btn.querySelector('[data-count]');
            var active = btn.getAttribute('data-react') === 'like' ? data.liked : data.favorited;
            var count = btn.getAttribute('data-react') === 'like' ? data.likeCount : data.favoriteCount;
            btn.classList.toggle('active', active);
            if (countEl) countEl.textContent = count;
            var svg = btn.querySelector('svg');
            if (svg) svg.setAttribute('fill', active ? 'currentColor' : 'none');
          })
          .catch(function (err) {
            showToast('操作失败：' + err.message, 'error');
          })
          .finally(function () { btn.disabled = false; });
      });
    });

    // 6. 复制当前页链接
    document.querySelectorAll('[data-copy-link]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var link = window.location.href.split('#')[0];
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(link).then(function () {
            showToast('链接已复制', 'success');
          }).catch(function () { showToast('复制失败，请手动复制地址栏', 'error'); });
        } else {
          showToast('当前浏览器不支持自动复制', 'error');
        }
      });
    });
  });

  // 轻量 Toast：页面已有 .toast-stack 就复用，没有则创建
  function showToast(message, type) {
    var stack = document.getElementById('toastStack');
    if (!stack) {
      stack = document.createElement('div');
      stack.id = 'toastStack';
      stack.className = 'toast-stack';
      document.body.appendChild(stack);
    }
    var toast = document.createElement('div');
    toast.className = 'toast toast-' + (type || 'info');
    toast.innerHTML = '<span class="toast-dot"></span><span></span><button type="button" class="toast-close">×</button>';
    toast.querySelector('span:nth-child(2)').textContent = message;
    stack.appendChild(toast);
    toast.querySelector('.toast-close').addEventListener('click', function () { toast.remove(); });
    setTimeout(function () {
      toast.style.opacity = '0';
      toast.style.transition = '.25s';
      setTimeout(function () { toast.remove(); }, 260);
    }, 3500);
  }

  window.showToast = showToast;
})();
