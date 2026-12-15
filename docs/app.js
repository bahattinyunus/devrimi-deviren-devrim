(function () {
  "use strict";

  const DATA = window.DEVRIM_DATA || {
    meta: {},
    asamalar: [],
    kavramlar: [],
    baglantilar: [],
    alintilar: []
  };

  const KATEGORI_RENK = {
    imge: "#c94238",
    kuram: "#4f9da6",
    dusunur: "#e5a93c"
  };

  const TEMA_ETIKET = {
    ust_akil: "A. Üst-Akıl ve Rasyonalitenin Sınırları",
    oz_yikim: "B. Devrimi Deviren Devrim (Öz-Yıkım)",
    put_sehri: "C. Put Şehri ve Yabancılaşma",
    fert_toplum: "D. Fert-Toplum Sentezi ve Sorumluluk"
  };

  const ASAMA_GORSEL = {
    asama_1: {
      src: "img/asama-1-put-sehri.jpg",
      etiket: "I. Aşama · Dekonstrüksiyon",
      aciklama: "Put şehrinin çözülüşü, surlardaki gedikler ve dağın sırtındaki atlılar."
    },
    asama_2: {
      src: "img/asama-2-epistemolojik-kopus.jpg",
      etiket: "II. Aşama · Epistemolojik Kırılma",
      aciklama: "Eski ölçülerin yıkılışı, öz-yıkım ve akılları aşan üst-idrak küresi."
    },
    asama_3: {
      src: "img/asama-3-batmayan-gunes.jpg",
      etiket: "III. Aşama · Yeni Nizam",
      aciklama: "Sırtına toplumu bindiren şahsiyet ve iki şak olmuş gökten doğan batmayan güneş."
    },
    butun: {
      src: "img/hero-banner.jpg",
      etiket: "Bütüncül Diyalektik",
      aciklama: "Put şehrinden epistemolojik kırılmaya ve batmayan güneşe uzanan bütünleşik ufuk."
    }
  };

  const SESLI = new Set(["a", "e", "ı", "i", "o", "ö", "u", "ü"]);
  const TURKCE_HARF = /[abcçdefgğhıijklmnoöprsştuüvyz]/;
  const SERT_SURTUNMELI = new Set(["f", "s", "ş", "h"]);
  const SERT_PATLAMALI = new Set(["p", "ç", "t", "k"]);

  let seciliDugumId = "devrimi_deviren_devrim";

  function trKucult(s) {
    return (s || "").replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase();
  }

  function baslatIstatistikler() {
    const strip = document.getElementById("stats-strip");
    if (!strip) return;
    strip.innerHTML = [
      `<span class="stat-pill"><strong>${DATA.kavramlar.length}</strong> Kavram &amp; Düşünür</span>`,
      `<span class="stat-pill"><strong>${DATA.baglantilar.length}</strong> Kuramsal Bağlantı</span>`,
      `<span class="stat-pill"><strong>${DATA.alintilar.length}</strong> Alıntı &amp; Kaynak</span>`,
      `<span class="stat-pill"><strong>3</strong> Diyalektik Aşama</span>`
    ].join("");
  }

  function sekmeleriKur() {
    const buttons = document.querySelectorAll(".tab-btn");
    const panels = document.querySelectorAll(".tab-panel");
    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const hedef = btn.dataset.tab;
        buttons.forEach((b) => b.classList.toggle("active", b === btn));
        panels.forEach((p) => p.classList.toggle("active", p.id === `tab-${hedef}`));
      });
    });
  }

  function dugumKonumlariniHesapla() {
    const sutunX = { asama_1: 170, asama_2: 490, asama_3: 810, butun: 490 };
    const gruplar = { asama_1: [], asama_2: [], asama_3: [], butun: [] };
    DATA.kavramlar.forEach((d) => {
      (gruplar[d.asama] || gruplar.asama_2).push(d);
    });

    const pozisyon = {};
    ["asama_1", "asama_2", "asama_3"].forEach((asama) => {
      const liste = gruplar[asama];
      const ustBosluk = 72;
      const altSinir = 565;
      const adim = liste.length > 1 ? (altSinir - ustBosluk) / (liste.length - 1) : 0;
      liste.forEach((d, idx) => {
        const kayma = (idx % 2 === 0 ? -42 : 42);
        pozisyon[d.id] = {
          x: sutunX[asama] + kayma,
          y: ustBosluk + idx * adim
        };
      });
    });

    gruplar.butun.forEach((d, idx) => {
      pozisyon[d.id] = { x: 490 + idx * 40, y: 42 };
    });

    return pozisyon;
  }

  function grafiCiz() {
    const svg = document.getElementById("graph-svg");
    if (!svg) return;

    const asamaFiltre = document.getElementById("filter-stage").value;
    const katFiltre = document.getElementById("filter-category").value;
    const arama = trKucult(document.getElementById("filter-search").value.trim());

    const pozisyon = dugumKonumlariniHesapla();
    const dugumMap = Object.fromEntries(DATA.kavramlar.map((d) => [d.id, d]));

    const uygunMu = (d) => {
      if (asamaFiltre !== "hepsi" && d.asama !== asamaFiltre) return false;
      if (katFiltre !== "hepsi" && d.kategori !== katFiltre) return false;
      if (arama) {
        const metin = trKucult(`${d.ad} ${d.disiplin} ${d.ozet} ${d.eser || ""}`);
        if (!metin.includes(arama)) return false;
      }
      return true;
    };

    const komsuSet = new Set();
    DATA.baglantilar.forEach((b) => {
      if (b.kaynak === seciliDugumId) komsuSet.add(b.hedef);
      if (b.hedef === seciliDugumId) komsuSet.add(b.kaynak);
    });

    let icerik = `
      <text class="svg-stage-label" x="170" y="24" text-anchor="middle">I. Dekonstrüksiyon</text>
      <text class="svg-stage-label" x="490" y="24" text-anchor="middle">II. Epistemolojik Kırılma</text>
      <text class="svg-stage-label" x="810" y="24" text-anchor="middle">III. Yeni Nizam</text>
    `;

    DATA.baglantilar.forEach((b) => {
      const p1 = pozisyon[b.kaynak];
      const p2 = pozisyon[b.hedef];
      if (!p1 || !p2) return;
      const aktif = b.kaynak === seciliDugumId || b.hedef === seciliDugumId;
      icerik += `<line class="svg-edge ${aktif ? "highlighted" : ""}" x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}"><title>${b.iliski}: ${b.aciklama}</title></line>`;
    });

    DATA.kavramlar.forEach((d) => {
      const p = pozisyon[d.id];
      if (!p) return;
      const gorunur = uygunMu(d);
      const secili = d.id === seciliDugumId;
      const komsu = komsuSet.has(d.id);
      const r = d.kategori === "imge" ? 11 : d.kategori === "kuram" ? 9 : 8;
      const renk = KATEGORI_RENK[d.kategori] || "#e5a93c";
      const kisaAd = d.ad.length > 22 ? d.ad.slice(0, 20) + "…" : d.ad;
      const sinif = [
        "svg-node",
        secili ? "selected" : "",
        !gorunur || (seciliDugumId && !secili && !komsu && !arama && asamaFiltre === "hepsi" && katFiltre === "hepsi" ? false : !gorunur) ? "dimmed" : ""
      ].join(" ");

      icerik += `
        <g class="${sinif}" data-id="${d.id}" transform="translate(${p.x}, ${p.y})">
          <circle r="${secili ? r + 3 : r}" fill="${renk}" stroke="${komsu ? "#e5a93c" : "#131722"}"></circle>
          <text y="${r + 13}">${kisaAd}</text>
        </g>
      `;
    });

    svg.innerHTML = icerik;

    svg.querySelectorAll(".svg-node").forEach((el) => {
      el.addEventListener("click", () => {
        seciliDugumId = el.dataset.id;
        grafiCiz();
        detayGuncelle(dugumMap[seciliDugumId]);
      });
    });
  }

  function detayGuncelle(dugum) {
    const panel = document.getElementById("node-detail");
    if (!panel || !dugum) return;

    const dugumMap = Object.fromEntries(DATA.kavramlar.map((d) => [d.id, d]));
    const baglantilar = DATA.baglantilar.filter(
      (b) => b.kaynak === dugum.id || b.hedef === dugum.id
    );
    const ilgiliAlintilar = DATA.alintilar.filter(
      (a) => (a.iliskili_dugumler || []).includes(dugum.id)
    );

    const komsuHtml = baglantilar
      .map((b) => {
        const karsiId = b.kaynak === dugum.id ? b.hedef : b.kaynak;
        const karsi = dugumMap[karsiId];
        if (!karsi) return "";
        return `
          <li>
            <button class="neighbor-btn" data-jump="${karsi.id}">
              <strong>${karsi.ad}</strong>
              <span class="neighbor-rel">${b.iliski} · ${b.aciklama}</span>
            </button>
          </li>
        `;
      })
      .join("");

    const alintiHtml = ilgiliAlintilar.length
      ? ilgiliAlintilar
          .map(
            (a) => `
          <div style="margin-top:0.6rem; padding:0.65rem; background:var(--bg-elevated); border-radius:8px; border-left:2px solid var(--accent-sun);">
            <div style="font-size:0.84rem; font-style:italic;">"${a.metin}"</div>
            <div style="font-size:0.76rem; color:var(--text-muted); margin-top:0.3rem;">— ${a.yazar}, ${a.eser}</div>
          </div>
        `
          )
          .join("")
      : `<p style="font-size:0.84rem; color:var(--text-muted);">Bu düğüme doğrudan bağlı alıntı bulunmuyor.</p>`;

    const gorsel = ASAMA_GORSEL[dugum.asama] || ASAMA_GORSEL.butun;

    panel.innerHTML = `
      <div
        class="detail-stage-visual"
        role="button"
        tabindex="0"
        data-lightbox-src="${gorsel.src}"
        data-lightbox-title="${dugum.ad} — ${gorsel.etiket}"
        data-lightbox-caption="${gorsel.aciklama}"
      >
        <img src="${gorsel.src}" alt="${dugum.ad} (${gorsel.etiket})" />
        <div class="detail-stage-caption">
          <span>${gorsel.etiket}</span>
          <span>Büyütmek için tıklayın</span>
        </div>
      </div>
      <div>
        <span class="badge">${dugum.kategori}</span>
        <span class="badge">${dugum.asama}</span>
      </div>
      <h2>${dugum.ad}</h2>
      <div class="detail-meta">${dugum.disiplin}${dugum.eser ? ` · <em>${dugum.eser}</em>` : ""}</div>
      <p style="font-size:0.93rem; margin-bottom:1rem;">${dugum.ozet}</p>

      <h3 style="font-size:0.86rem; color:var(--accent-sun); text-transform:uppercase; letter-spacing:0.05em;">
        Bağlı Kavramlar (${baglantilar.length})
      </h3>
      <ul class="neighbor-list">${komsuHtml}</ul>

      <h3 style="font-size:0.86rem; color:var(--accent-sun); text-transform:uppercase; letter-spacing:0.05em; margin-top:1.1rem;">
        İlişkili Alıntılar (${ilgiliAlintilar.length})
      </h3>
      ${alintiHtml}
    `;

    panel.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => {
        seciliDugumId = btn.dataset.jump;
        grafiCiz();
        detayGuncelle(dugumMap[seciliDugumId]);
      });
    });
  }

  function alintilariCiz() {
    const grid = document.getElementById("quotes-grid");
    if (!grid) return;

    const tema = document.getElementById("quote-theme").value;
    const tur = document.getElementById("quote-type").value;
    const arama = trKucult(document.getElementById("quote-search").value.trim());

    const filtreli = DATA.alintilar.filter((a) => {
      if (tema !== "hepsi" && a.tema !== tema) return false;
      if (tur !== "hepsi" && a.tur !== tur) return false;
      if (arama) {
        const metin = trKucult(`${a.yazar} ${a.eser} ${a.metin} ${(a.etiketler || []).join(" ")}`);
        if (!metin.includes(arama)) return false;
      }
      return true;
    });

    if (!filtreli.length) {
      grid.innerHTML = `<p style="color:var(--text-muted);">Seçili filtrelere uygun alıntı bulunamadı.</p>`;
      return;
    }

    grid.innerHTML = filtreli
      .map(
        (a) => `
      <article class="quote-card">
        <div>
          <div style="margin-bottom:0.6rem;">
            <span class="badge">${TEMA_ETIKET[a.tema] ? a.tema : a.tema}</span>
            <span class="badge">${a.tur === "dogrudan_alinti" ? "Doğrudan Alıntı" : "Kavramsal Özet"}</span>
          </div>
          <blockquote class="quote-text">${a.metin}</blockquote>
        </div>
        <div>
          <div class="quote-author">${a.yazar}</div>
          <div class="quote-work">${a.eser} · ${a.donem}</div>
        </div>
      </article>
    `
      )
      .join("");
  }

  function heceSay(metin) {
    return Array.from(trKucult(metin)).filter((c) => SESLI.has(c)).length;
  }

  function dizeDurakCoz(dize, duraklar) {
    const kelimeler = dize.trim().split(/\s+/).filter(Boolean);
    const hedefToplam = duraklar.reduce((a, b) => a + b, 0);
    const toplam = kelimeler.reduce((s, k) => s + heceSay(k), 0);
    if (toplam !== hedefToplam) {
      return { uygun: false, toplam, hedefToplam, gorunum: dize.trim() };
    }
    const bolumler = [];
    let grup = [];
    let biriken = 0;
    let idx = 0;
    for (const k of kelimeler) {
      grup.push(k);
      biriken += heceSay(k);
      if (idx < duraklar.length && biriken === duraklar[idx]) {
        bolumler.push(grup.join(" "));
        grup = [];
        biriken = 0;
        idx += 1;
      } else if (idx < duraklar.length && biriken > duraklar[idx]) {
        return { uygun: false, toplam, hedefToplam, gorunum: dize.trim() };
      }
    }
    const uygun = idx === duraklar.length && grup.length === 0;
    return {
      uygun,
      toplam,
      hedefToplam,
      gorunum: uygun ? bolumler.join(" / ") : dize.trim()
    };
  }

  function sonKelime(dize) {
    const eslesme = trKucult(dize).match(/[a-zçğıöşü]+/g);
    return eslesme ? eslesme[eslesme.length - 1] : "";
  }

  function kafiyeAnahtari(kelime) {
    if (!kelime) return "";
    let sonSesli = -1;
    for (let i = kelime.length - 1; i >= 0; i -= 1) {
      if (SESLI.has(kelime[i])) {
        sonSesli = i;
        break;
      }
    }
    if (sonSesli === -1) return kelime.slice(-2);
    const kuyruk = kelime.slice(sonSesli);
    return kuyruk.length >= 2 ? kuyruk : kelime.slice(Math.max(0, sonSesli - 1));
  }

  function vezinHesapla() {
    const input = document.getElementById("meter-input");
    const kalipInput = document.getElementById("meter-pattern");
    const output = document.getElementById("meter-output");
    if (!input || !output) return;

    const duraklar = (kalipInput.value || "7+7")
      .split("+")
      .map((s) => parseInt(s.trim(), 10))
      .filter((n) => Number.isFinite(n) && n > 0);
    const hedefDurak = duraklar.length ? duraklar : [7, 7];

    const dizeler = input.value
      .split(/\r?\n/)
      .map((d) => d.trim())
      .filter(Boolean);

    const harfler = Array.from(trKucult(input.value)).filter((c) => TURKCE_HARF.test(c));
    const unsuzler = harfler.filter((c) => !SESLI.has(c));
    const seSayisi = unsuzler.filter((c) => c === "ş").length;
    const sertSurt = unsuzler.filter((c) => SERT_SURTUNMELI.has(c)).length;
    const sertPat = unsuzler.filter((c) => SERT_PATLAMALI.has(c)).length;

    const harfKodlari = "abcdefghijklmnopqrstuvwxyz";
    const ekHarf = {};
    let sema = "";
    const satirlarHtml = dizeler
      .map((d, idx) => {
        const coz = dizeDurakCoz(d, hedefDurak);
        const sk = sonKelime(d);
        const anahtar = kafiyeAnahtari(sk);
        if (!ekHarf[anahtar]) {
          ekHarf[anahtar] = harfKodlari[Object.keys(ekHarf).length % harfKodlari.length];
        }
        sema += ekHarf[anahtar];
        return `
          <tr>
            <td>${idx + 1}</td>
            <td><strong>${coz.toplam}</strong></td>
            <td class="${coz.uygun ? "meter-ok" : "meter-warn"}">${coz.uygun ? "Uygun" : `Hedef ${coz.hedefToplam}`}</td>
            <td>${coz.gorunum}</td>
          </tr>
        `;
      })
      .join("");

    const seOrani = unsuzler.length ? ((seSayisi / unsuzler.length) * 100).toFixed(2) : "0.00";
    output.innerHTML = `
      <div class="stats-strip" style="margin-bottom:0.8rem;">
        <span class="stat-pill">Kafiye Şeması: <strong>${sema || "-"}</strong></span>
        <span class="stat-pill">'ş' Yoğunluğu: <strong>${seSayisi} (%${seOrani})</strong></span>
        <span class="stat-pill">Sert Sürtünmeli (fsşh): <strong>${sertSurt}</strong></span>
        <span class="stat-pill">Sert Patlamalı (pçtk): <strong>${sertPat}</strong></span>
      </div>
      <table class="meter-table">
        <thead>
          <tr><th>#</th><th>Hece</th><th>Durak</th><th>Durak İşaretli Dize</th></tr>
        </thead>
        <tbody>${satirlarHtml}</tbody>
      </table>
    `;
  }

  document.addEventListener("DOMContentLoaded", () => {
    baslatIstatistikler();
    sekmeleriKur();

    ["filter-stage", "filter-category", "filter-search"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", grafiCiz);
      document.getElementById(id)?.addEventListener("change", grafiCiz);
    });

    ["quote-theme", "quote-type", "quote-search"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", alintilariCiz);
      document.getElementById(id)?.addEventListener("change", alintilariCiz);
    });

    document.getElementById("meter-input")?.addEventListener("input", vezinHesapla);
    document.getElementById("meter-pattern")?.addEventListener("change", vezinHesapla);

    galeriyiKur();

    const dugumMap = Object.fromEntries(DATA.kavramlar.map((d) => [d.id, d]));
    grafiCiz();
    detayGuncelle(dugumMap[seciliDugumId] || DATA.kavramlar[0]);
    alintilariCiz();
    vezinHesapla();
  });

  function lightboxAc(src, baslik, aciklama) {
    const modal = document.getElementById("lightbox-modal");
    const img = document.getElementById("lightbox-img");
    const title = document.getElementById("lightbox-title");
    const caption = document.getElementById("lightbox-caption");
    if (!modal || !img || !title || !caption) return;

    img.src = src;
    img.alt = baslik || "";
    title.textContent = baslik || "";
    caption.textContent = aciklama || "";
    modal.hidden = false;
    modal.classList.add("open");
  }

  function lightboxKapat() {
    const modal = document.getElementById("lightbox-modal");
    const img = document.getElementById("lightbox-img");
    if (!modal) return;
    modal.classList.remove("open");
    modal.hidden = true;
    if (img) img.src = "";
  }

  function galeriyiKur() {
    const modal = document.getElementById("lightbox-modal");
    const closeBtn = document.getElementById("lightbox-close");

    document.addEventListener("click", (e) => {
      const lightboxTetik = e.target.closest("[data-lightbox-src]");
      if (lightboxTetik) {
        lightboxAc(
          lightboxTetik.dataset.lightboxSrc,
          lightboxTetik.dataset.lightboxTitle,
          lightboxTetik.dataset.lightboxCaption
        );
        return;
      }

      const filtreBtn = e.target.closest("[data-filter-stage]");
      if (filtreBtn) {
        const hedefAsama = filtreBtn.dataset.filterStage;
        const stageSelect = document.getElementById("filter-stage");
        const graphTabBtn = document.querySelector('.tab-btn[data-tab="graph"]');
        if (stageSelect) stageSelect.value = hedefAsama;
        if (graphTabBtn) graphTabBtn.click();
        grafiCiz();
      }
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        lightboxKapat();
        return;
      }
      if ((e.key === "Enter" || e.key === " ") && document.activeElement?.hasAttribute("data-lightbox-src")) {
        e.preventDefault();
        const el = document.activeElement;
        lightboxAc(el.dataset.lightboxSrc, el.dataset.lightboxTitle, el.dataset.lightboxCaption);
      }
    });

    closeBtn?.addEventListener("click", lightboxKapat);
    modal?.addEventListener("click", (e) => {
      if (e.target === modal) lightboxKapat();
    });
  }
})();
