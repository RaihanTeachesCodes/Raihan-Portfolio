/* Admin page behaviour: visual editors, image uploads inside posts, delete confirmation, unsaved-changes warning. */
(function () {
  "use strict";
  var csrf = document.querySelector('meta[name="csrf-token"]').content;

  function uploadImage(quill) {
    var input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.onchange = function () {
      var file = input.files[0];
      if (!file) return;
      var data = new FormData();
      data.append("image", file);
      var range = quill.getSelection(true);
      quill.insertText(range.index, "Uploading image…", { italic: true });
      fetch("/admin/upload", { method: "POST", body: data, headers: { "X-CSRF-Token": csrf }, credentials: "same-origin" })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, body: j }; }); })
        .then(function (res) {
          quill.deleteText(range.index, "Uploading image…".length);
          if (!res.ok) throw new Error(res.body.error || "Upload failed");
          quill.insertEmbed(range.index, "image", res.body.url, "user");
          quill.setSelection(range.index + 1);
        })
        .catch(function (err) {
          alert("Could not upload the image: " + err.message);
        });
    };
    input.click();
  }

  var editors = [];
  document.querySelectorAll(".editor").forEach(function (el) {
    var form = el.closest("form");
    var hidden = form.querySelector('input[type=hidden][name="' + el.dataset.for + '"]');
    var quill = new Quill(el, {
      theme: "snow",
      placeholder: "Start writing…",
      modules: {
        toolbar: {
          container: [
            [{ header: [2, 3, false] }],
            ["bold", "italic", "underline", "strike"],
            [{ list: "ordered" }, { list: "bullet" }],
            ["blockquote", "code-block", "link", "image"],
            ["clean"]
          ],
          handlers: { image: function () { uploadImage(quill); } }
        }
      }
    });
    if (hidden.value) quill.clipboard.dangerouslyPasteHTML(hidden.value);  // stored HTML is already sanitised
    quill.history.clear();
    editors.push({ quill: quill, hidden: hidden });
  });

  var dirty = false;
  document.querySelectorAll("form.form").forEach(function (form) {
    form.addEventListener("input", function () { dirty = true; });
    form.addEventListener("change", function () { dirty = true; });
    form.addEventListener("submit", function () {
      editors.forEach(function (e) {
        if (form.contains(e.hidden)) e.hidden.value = e.quill.getLength() > 1 ? e.quill.getSemanticHTML() : "";
      });
      dirty = false;
    });
  });
  editors.forEach(function (e) { e.quill.on("text-change", function (d, o, source) { if (source === "user") dirty = true; }); });
  window.addEventListener("beforeunload", function (ev) {
    if (dirty) { ev.preventDefault(); ev.returnValue = ""; }
  });

  /* ---------- image cropping ---------- */
  var modal = document.querySelector(".crop-modal");
  var cropImg = modal && modal.querySelector(".crop-stage img");
  var cropper = null;

  // Show the crop window; resolves {crop, preview} or null when cancelled.
  function openCropper(src, shape, count) {
    return new Promise(function (resolve) {
      var free = !!shape.free;
      modal.querySelector(".crop-note").textContent = free
        ? "Drag the corners to cut away anything around the logo, or just click “Use this crop”."
        : "This image shows " + shape.where + " as a " + shape.label + " image. Drag and resize the frame to choose what is visible.";
      modal.querySelector(".crop-count").textContent = count || "";
      modal.hidden = false;
      document.body.classList.add("no-scroll");

      function finish(result) {
        modal.hidden = true;
        document.body.classList.remove("no-scroll");
        ok.removeEventListener("click", onOk);
        cancel.removeEventListener("click", onCancel);
        if (cropper) { cropper.destroy(); cropper = null; }
        cropImg.removeAttribute("src");
        resolve(result);
      }
      function onOk() {
        if (!cropper) return;
        var d = cropper.getData(true), im = cropper.getImageData();
        var canvas = cropper.getCroppedCanvas({ maxWidth: 480, maxHeight: 480 });
        finish({
          crop: { x: d.x, y: d.y, w: d.width, h: d.height, iw: im.naturalWidth, ih: im.naturalHeight },
          preview: canvas ? canvas.toDataURL("image/jpeg", 0.8) : ""
        });
      }
      function onCancel() { finish(null); }
      var ok = modal.querySelector(".js-crop-ok"), cancel = modal.querySelector(".js-crop-cancel");
      ok.addEventListener("click", onOk);
      cancel.addEventListener("click", onCancel);

      cropImg.onload = function () {
        cropper = new Cropper(cropImg, {
          aspectRatio: free ? NaN : shape.w / shape.h,
          viewMode: 1,
          autoCropArea: 1,
          checkOrientation: false,  // the browser already applies photo rotation
          background: false,
          zoomOnWheel: false,
          movable: false
        });
      };
      cropImg.onerror = function () { alert("This image could not be opened."); finish(null); };
      cropImg.src = src;
    });
  }

  function shapeOf(el) {
    try { return JSON.parse(el.dataset.shape || "null"); } catch (e) { return null; }
  }

  // Single image fields
  document.querySelectorAll(".image-field").forEach(function (field) {
    var shape = shapeOf(field);
    if (!shape || !modal) return;
    var name = field.dataset.name;
    var input = field.querySelector('input[type=file]');
    var thumb = field.querySelector("img.thumb");
    var originalThumb = thumb.getAttribute("src");
    var cropField = field.querySelector('input[name="' + name + '__crop"]');
    var recropField = field.querySelector('input[name="' + name + '__recrop"]');

    input.addEventListener("change", function () {
      var file = input.files[0];
      cropField.value = "";
      if (!file) return;
      var url = URL.createObjectURL(file);
      openCropper(url, shape).then(function (res) {
        URL.revokeObjectURL(url);
        if (!res) {  // cancelled: forget the chosen file
          input.value = "";
          thumb.src = originalThumb || "";
          thumb.hidden = !originalThumb;
          return;
        }
        cropField.value = JSON.stringify(res.crop);
        recropField.value = "";
        thumb.src = res.preview;
        thumb.hidden = false;
      });
    });

    var btn = field.querySelector(".js-recrop");
    if (btn) btn.addEventListener("click", function () {
      openCropper(btn.dataset.src, shape).then(function (res) {
        if (!res) return;
        recropField.value = JSON.stringify(res.crop);
        thumb.src = res.preview;
        dirty = true;
      });
    });
  });

  // Gallery fields (several images)
  document.querySelectorAll(".images-field").forEach(function (field) {
    var shape = shapeOf(field);
    if (!shape || !modal) return;
    var name = field.dataset.name;
    var input = field.querySelector('input[type=file]');
    var cropsField = field.querySelector('input[name="' + name + '__crops"]');
    var recropField = field.querySelector('input[name="' + name + '__recrop"]');
    var previews = field.querySelector(".new-previews");
    var recrops = {};

    input.addEventListener("change", function () {
      var files = Array.prototype.slice.call(input.files);
      var kept = [], crops = [];
      previews.innerHTML = "";
      cropsField.value = "";
      (function next(i) {
        if (i >= files.length) {
          var dt = new DataTransfer();
          kept.forEach(function (f) { dt.items.add(f); });
          input.files = dt.files;
          cropsField.value = JSON.stringify(crops);
          return;
        }
        var url = URL.createObjectURL(files[i]);
        openCropper(url, shape, files.length > 1 ? "Image " + (i + 1) + " of " + files.length : "").then(function (res) {
          URL.revokeObjectURL(url);
          if (res) {
            kept.push(files[i]);
            crops.push(res.crop);
            var img = document.createElement("img");
            img.src = res.preview;
            var wrap = document.createElement("div");
            wrap.className = "gallery-item";
            wrap.appendChild(img);
            var note = document.createElement("span");
            note.className = "hint";
            note.textContent = "New";
            wrap.appendChild(note);
            previews.appendChild(wrap);
          }
          next(i + 1);
        });
      })(0);
    });

    field.querySelectorAll(".js-recrop").forEach(function (btn) {
      btn.addEventListener("click", function () {
        openCropper(btn.dataset.src, shape).then(function (res) {
          if (!res) return;
          recrops[btn.dataset.img] = res.crop;
          recropField.value = JSON.stringify(recrops);
          field.querySelector('img[data-img="' + btn.dataset.img + '"]').src = res.preview;
          dirty = true;
        });
      });
    });
  });

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (ev) {
      if (!confirm(form.dataset.confirm)) ev.preventDefault();
      else dirty = false;
    });
  });
})();
