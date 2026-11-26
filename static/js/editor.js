/* 拾光笔记 · 富文本编辑器（contenteditable + execCommand，无外部依赖） */
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    var form = document.getElementById('noteForm');
    var editor = document.getElementById('editorArea');
    if (!form || !editor) return;

    var toolbar = document.getElementById('editorToolbar');
    var contentInput = document.getElementById('contentInput');
    var wordCount = document.getElementById('wordCount');
    var imageInput = document.getElementById('editorImageInput');
    var uploadUrl = editor.getAttribute('data-upload-url');
    var savedRange = null;

    // ---------- 正文同步与字数 ----------
    function syncContent() {
      contentInput.value = editor.innerHTML;
    }
    function updateCount() {
      var text = (editor.innerText || '').replace(/\s+/g, '');
      if (wordCount) wordCount.textContent = text.length;
    }
    editor.addEventListener('input', function () {
      syncContent();
      updateCount();
    });
    editor.addEventListener('blur', syncContent);
    updateCount();

    form.addEventListener('submit', function () {
      syncContent();
    });

    // ---------- 工具栏 ----------
    if (toolbar) {
      toolbar.addEventListener('mousedown', function (event) {
        if (event.target.closest('.toolbar-btn')) event.preventDefault();
      });

      toolbar.addEventListener('click', function (event) {
        var btn = event.target.closest('.toolbar-btn');
        if (!btn) return;
        editor.focus();

        var cmd = btn.getAttribute('data-cmd');
        var block = btn.getAttribute('data-block');
        if (cmd) {
          document.execCommand(cmd, false, null);
        } else if (block) {
          document.execCommand('formatBlock', false, '<' + block + '>');
        } else if (btn.hasAttribute('data-link')) {
          var url = window.prompt('请输入链接地址（http/https）', 'https://');
          if (url && /^https?:\/\//i.test(url)) {
            document.execCommand('createLink', false, url);
          } else if (url) {
            window.showToast('链接需以 http:// 或 https:// 开头', 'error');
          }
        } else if (btn.hasAttribute('data-image')) {
          saveSelection();
          imageInput.click();
        }
        syncContent();
        updateCount();
      });
    }

    // ---------- 选区保存 / 恢复（插图后光标回到图片后面） ----------
    function saveSelection() {
      var sel = window.getSelection();
      if (sel.rangeCount && editor.contains(sel.anchorNode)) {
        savedRange = sel.getRangeAt(0).cloneRange();
      }
    }
    function restoreSelection() {
      if (!savedRange) return;
      editor.focus();
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(savedRange);
    }

    // ---------- 编辑器插图上传 ----------
    if (imageInput) {
      imageInput.addEventListener('change', function () {
        var file = imageInput.files && imageInput.files[0];
        if (!file) return;
        if (file.size > 5 * 1024 * 1024) {
          window.showToast('图片不能超过 5MB', 'error');
          imageInput.value = '';
          return;
        }
        if (!uploadUrl) {
          window.showToast('未配置上传地址', 'error');
          return;
        }

        var data = new FormData();
        data.append('image', file);
        window.showToast('图片上传中…', 'info');

        fetch(uploadUrl, { method: 'POST', body: data, credentials: 'same-origin' })
          .then(function (res) { return res.json().then(function (body) { return { ok: res.ok, body: body }; }); })
          .then(function (result) {
            if (!result.ok) throw new Error(result.body.error || '上传失败');
            restoreSelection();
            var img = document.createElement('img');
            img.src = result.body.url;
            img.alt = file.name;
            if (savedRange) {
              savedRange.insertNode(img);
              var range = document.createRange();
              range.setStartAfter(img);
              range.collapse(true);
              var sel = window.getSelection();
              sel.removeAllRanges();
              sel.addRange(range);
            } else {
              editor.appendChild(img);
            }
            savedRange = null;
            syncContent();
            window.showToast('图片已插入正文', 'success');
          })
          .catch(function (err) {
            window.showToast(err.message, 'error');
          })
          .finally(function () { imageInput.value = ''; });
      });
    }

    // ---------- 封面图预览 ----------
    var coverInput = document.getElementById('coverInput');
    var coverPreview = document.getElementById('coverPreview');
    var coverDrop = document.getElementById('coverDrop');
    if (coverInput && coverPreview) {
      coverInput.addEventListener('change', function () {
        var file = coverInput.files && coverInput.files[0];
        if (!file) return;
        if (file.size > 5 * 1024 * 1024) {
          window.showToast('封面图不能超过 5MB', 'error');
          coverInput.value = '';
          return;
        }
        var reader = new FileReader();
        reader.onload = function (event) {
          coverPreview.src = event.target.result;
          coverPreview.style.display = 'block';
          if (coverDrop) coverDrop.classList.add('has-image');
        };
        reader.readAsDataURL(file);
      });
    }

    // ---------- 标签选择（多对多，最多 5 个） ----------
    var tagPicker = document.getElementById('tagPicker');
    var tagsInput = document.getElementById('tagsInput');
    var newTagInput = document.getElementById('newTagInput');
    var addTagBtn = document.getElementById('addTagBtn');

    function currentTags() {
      return (tagsInput.value || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean);
    }
    function setTags(list) {
      var unique = [];
      list.forEach(function (name) {
        if (unique.indexOf(name) === -1) unique.push(name);
      });
      if (unique.length > 5) {
        unique = unique.slice(0, 5);
        window.showToast('最多选择 5 个标签', 'error');
      }
      tagsInput.value = unique.join(',');
      syncChips();
    }
    function syncChips() {
      var tags = currentTags();
      tagPicker.querySelectorAll('.tag-option').forEach(function (chip) {
        chip.classList.toggle('selected', tags.indexOf(chip.getAttribute('data-name')) !== -1);
      });
    }
    function addChip(name) {
      var existing = tagPicker.querySelector('.tag-option[data-name="' + name.replace(/"/g, '\\"') + '"]');
      if (existing) {
        if (existing.classList.contains('selected')) {
          setTags(currentTags().filter(function (t) { return t !== name; }));
        } else {
          setTags(currentTags().concat(name));
        }
        return;
      }
      var chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'tag-option selected';
      chip.setAttribute('data-name', name);
      chip.textContent = name;
      tagPicker.appendChild(chip);
      setTags(currentTags().concat(name));
    }

    if (tagPicker && tagsInput) {
      var initial = currentTags();
      initial.forEach(addChip);
      syncChips();

      tagPicker.addEventListener('click', function (event) {
        var chip = event.target.closest('.tag-option');
        if (!chip) return;
        var name = chip.getAttribute('data-name');
        if (chip.classList.contains('selected')) {
          setTags(currentTags().filter(function (t) { return t !== name; }));
        } else {
          setTags(currentTags().concat(name));
        }
      });

      if (addTagBtn && newTagInput) {
        var addNew = function () {
          var name = newTagInput.value.trim().slice(0, 30);
          if (!name) return;
          if (currentTags().indexOf(name) === -1 && currentTags().length >= 5) {
            window.showToast('最多选择 5 个标签', 'error');
            return;
          }
          addChip(name);
          newTagInput.value = '';
        };
        addTagBtn.addEventListener('click', addNew);
        newTagInput.addEventListener('keydown', function (event) {
          if (event.key === 'Enter') {
            event.preventDefault();
            addNew();
          }
        });
      }
    }
  });
})();
