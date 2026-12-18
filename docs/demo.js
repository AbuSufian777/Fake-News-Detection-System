/* Offline AI-text style check for the GitHub Pages demo.
 * This is a JavaScript port of fnd/ai_detect.py's HeuristicAIDetector.
 * It is a weak signal, not proof.
 */
(function () {
  "use strict";

  var AI_THRESHOLD = 70;
  var HUMAN_THRESHOLD = 35;
  var MIN_HEURISTIC_CHARS = 100;
  var WORD_RE = /[A-Za-z][A-Za-z'’-]*/g;
  var SENTENCE_SPLIT_RE = /[.!?]+(?:\s+|$)/;
  var CONTRACTION_RE = /\b\w+(?:'|’)t\b|\b(?:i'm|i've|i'll|i'd|you're|we're|they're|it's|that's|there's|what's|let's|he's|she's)\b/gi;
  var EMOJI_RE = /[\u{1F300}-\u{1FAFF}\u2600-\u27BF]/u;
  var LIST_RE = /^\s*(?:\d+[.)]|[-*•])\s+/gm;

  var AI_MARKERS = [
    "furthermore",
    "moreover",
    "in conclusion",
    "additionally",
    "it is important to note",
    "delve",
    "tapestry",
    "landscape",
    "navigate",
    "crucial",
    "overall",
    "ultimately",
    "comprehensive",
    "multifaceted",
    "underscores",
    "underscored",
    "pivotal",
    "leveraging",
    "foster",
    "realm",
    "testament",
    "notably",
    "in today's",
    "ever-evolving",
    "plays a vital role",
    "it is worth noting",
    "key takeaways",
    "in summary",
    "consequently",
    "nevertheless",
    "thereby",
    "enhance"
  ];

  var HUMAN_MARKERS = [
    "lol",
    "haha",
    "omg",
    "pls",
    "plz",
    "btw",
    "idk",
    "tbh",
    "smh",
    "gonna",
    "wanna",
    "kinda",
    "ain't",
    "lmao",
    "wtf",
    "bro",
    "seriously"
  ];

  var FIRST_PERSON = new Set([
    "i",
    "i'm",
    "i've",
    "we",
    "we're",
    "you",
    "you're",
    "my",
    "our",
    "your",
    "me",
    "us"
  ]);

  var SAMPLE_TEXT =
    "The central bank raised its policy interest rate by 25 basis points on " +
    "Thursday. It said inflation remains above the target range. The next " +
    "meeting is scheduled for February.";

  function wordsOf(value) {
    return String(value || "").match(WORD_RE) || [];
  }

  function normalizeWhitespace(value) {
    return String(value || "").replace(/\s+/g, " ").trim();
  }

  function escapeRegExp(value) {
    return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  function countPhrase(lower, phrase) {
    var re = new RegExp("\\b" + escapeRegExp(phrase) + "\\b", "g");
    var matches = lower.match(re);
    return matches ? matches.length : 0;
  }

  function sigmoid(value) {
    return 1 / (1 + Math.exp(-value));
  }

  function round1(value) {
    return Math.round(value * 10) / 10;
  }

  function analyze(text) {
    var rawText = String(text || "");
    var cleaned = normalizeWhitespace(rawText);
    var words = wordsOf(cleaned);
    var wordCount = words.length;

    if (cleaned.length < MIN_HEURISTIC_CHARS || wordCount < 20) {
      return {
        label: "Uncertain",
        aiProbability: 50,
        reason: "The text is too short for a reliable AI-text style check.",
        signals: []
      };
    }

    var logit = -1;
    var contributions = [];

    function add(delta, message) {
      logit += delta;
      contributions.push({ delta: delta, message: message });
    }

    var lower = cleaned.toLowerCase();
    var rawLower = rawText.toLowerCase();

    // 1. Sentence-length uniformity (low burstiness is common in AI text).
    var sentences = cleaned.split(SENTENCE_SPLIT_RE).filter(function (part) {
      return wordsOf(part).length >= 3;
    });
    if (sentences.length >= 3) {
      var lengths = sentences.map(function (part) {
        return wordsOf(part).length;
      });
      var meanLength =
        lengths.reduce(function (total, length) {
          return total + length;
        }, 0) / lengths.length;
      var variance =
        lengths.reduce(function (total, length) {
          return total + Math.pow(length - meanLength, 2);
        }, 0) / lengths.length;
      var variation = meanLength ? Math.sqrt(variance) / meanLength : 0;
      if (variation < 0.35) {
        add(
          0.8,
          "very even sentence lengths (variation " + variation.toFixed(2) + ")"
        );
      } else if (variation > 0.7) {
        add(
          -1.2,
          "varied sentence lengths (variation " + variation.toFixed(2) + ")"
        );
      }
      if (meanLength >= 24) {
        add(0.3, "long sentences on average");
      }
    }

    // 2. Formulaic AI-style phrases.
    var aiHits = AI_MARKERS.filter(function (marker) {
      return countPhrase(lower, marker) > 0;
    });
    if (aiHits.length >= 2) {
      add(
        Math.min(3, 0.7 * aiHits.length),
        "formulaic phrases: " + aiHits.slice(0, 4).join(", ")
      );
    } else if (aiHits.length === 1) {
      add(0.35, "one formulaic phrase: " + aiHits[0]);
    }

    // 3. Informal human markers and contractions.
    var humanHits = HUMAN_MARKERS.filter(function (marker) {
      return countPhrase(lower, marker) > 0;
    });
    if (humanHits.length) {
      add(
        -Math.min(1.8, 0.6 * humanHits.length),
        "informal wording: " + humanHits.slice(0, 4).join(", ")
      );
    }

    var contractions = cleaned.match(CONTRACTION_RE);
    var contractionCount = contractions ? contractions.length : 0;
    if (wordCount >= 40 && contractionCount === 0) {
      add(0.25, "no contractions at all");
    } else if ((contractionCount / wordCount) * 100 >= 1) {
      add(-1.0, "frequent contractions");
    }

    // 4. Punctuation and formatting that people use in casual writing.
    var exclamations = (cleaned.match(/!/g) || []).length;
    var capitals = words.filter(function (word) {
      return word.length >= 3 && word === word.toUpperCase();
    }).length;
    if (exclamations >= 2 || capitals >= 2 || EMOJI_RE.test(cleaned)) {
      add(-1.3, "exclamation marks, all-caps or emoji");
    }

    var listItems = (rawText.match(LIST_RE) || []).length;
    if (listItems >= 2) {
      add(0.7, "list-like structure");
    }

    // 5. Personal, conversational voice.
    var firstPerson = words.filter(function (word) {
      return FIRST_PERSON.has(word.toLowerCase());
    }).length;
    if (firstPerson / wordCount >= 0.02) {
      add(-0.7, "personal, conversational voice");
    }

    // 6. Explicit AI self-reference (rare, but strong when present).
    if (
      rawLower.indexOf("as an ai language model") !== -1 ||
      rawLower.indexOf("as a large language model") !== -1
    ) {
      add(3.0, "mentions being an AI language model");
    }

    logit = Math.max(-4, Math.min(4, logit));
    var probability = round1(Math.min(97, Math.max(3, sigmoid(logit) * 100)));

    var label;
    var reason;
    if (probability >= AI_THRESHOLD) {
      label = "AI-generated";
      reason =
        "The wording shows several style signs that are common in AI-generated text.";
    } else if (probability <= HUMAN_THRESHOLD) {
      label = "Human-written";
      reason = "The wording shows several signs of informal human writing.";
    } else {
      label = "Uncertain";
      reason =
        "The style signals are mixed or weak, so no clear answer is given.";
    }

    contributions.sort(function (left, right) {
      return Math.abs(right.delta) - Math.abs(left.delta);
    });

    return {
      label: label,
      aiProbability: probability,
      reason: reason,
      signals: contributions.slice(0, 4).map(function (item) {
        return item.message;
      })
    };
  }

  function render(result) {
    var panel = document.getElementById("result");
    var label = document.getElementById("result-label");
    var probability = document.getElementById("result-probability");
    var reason = document.getElementById("result-reason");
    var signals = document.getElementById("result-signals");

    if (!panel || !label || !probability || !reason || !signals) return;

    label.textContent = result.label;
    label.className =
      "ai-tag " + result.label.toLowerCase().replace(/\s+/g, "-");
    probability.textContent = result.aiProbability.toFixed(1) + "%";
    reason.textContent = result.reason;

    signals.textContent = "";
    if (result.signals.length) {
      result.signals.forEach(function (message) {
        var item = document.createElement("li");
        item.textContent = message;
        signals.appendChild(item);
      });
    } else {
      var item = document.createElement("li");
      item.textContent = "No strong style signal was found.";
      signals.appendChild(item);
    }

    panel.hidden = false;
  }

  function init() {
    var form = document.getElementById("ai-form");
    var textarea = document.getElementById("article-text");
    var sample = document.getElementById("sample-button");

    if (form && textarea) {
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        render(analyze(textarea.value));
      });
    }

    if (sample && textarea) {
      sample.addEventListener("click", function () {
        textarea.value = SAMPLE_TEXT;
        textarea.focus();
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
