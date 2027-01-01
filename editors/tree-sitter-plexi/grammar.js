// The shape of plexi, for the colors in an editor, and for what it can fold and list.
//
// This is not the language: python/compiler/parser.py is. What a file is made of has a shape here. What is inside a function is only words, signs and
// blocks. So a line that is half written never spoils the colors of the rest, and nobody has to keep two grammars the same. What a name really
// is, the language server knows, because it asks the compiler.
//
// Nearly every word of plexi can also be a name. In front of a = or a dot, and behind a dot, it is one.

const SOFT = ["add", "announce", "announces", "as", "at", "below", "clear", "count", "each", "expects", "find", "for", "from", "has", "in", "inbox", "into", "load",
  "meets", "named", "nearest", "order", "part", "promises", "read", "remove", "repeat", "save", "spill", "stop", "sum", "take", "tell", "to", "together", "told",
  "touching", "until", "wait", "with", "within", "without"];
const HARD = ["and", "or", "not", "where", "when", "otherwise", "return", "choose"];
const PLACES = ["by", "contract", "file", "gpu", "near", "of", "on", "outside", "packed", "room", "says", "shows", "skip", "story", "table", "use", "uses"];      // words only in some places
const ALWAYS = ["layout", "memory", "def", "constant"];

const list = (one) => seq(one, repeat(seq(",", one)));
const names = ($, words) => words.map((word) => alias(word, $.identifier));

module.exports = grammar({
  name: "plexi",
  word: ($) => $.identifier,
  conflicts: ($) => [[$._name, $.group]],
  extras: ($) => [/\s/, $.comment],

  rules: {
    source_file: ($) => repeat(choice($.use, $.layout, $.file_layout, $.memory, $.constant, $.table, $.contract, $.outside, $.function, $.story, $.rule)),

    comment: () => token(seq("//", /[^\n]*/)),
    identifier: () => /[A-Za-z][A-Za-z0-9_]*/,
    number: () => /[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?/,
    index: () => token.immediate(/[0-9]+/),
    text: () => /"[^"\n]*"/,
    boolean: () => choice("true", "false"),
    _name: ($) => choice($.identifier, ...names($, SOFT), ...names($, PLACES)),

    use: ($) => seq("use", field("name", $._name)),

    layout: ($) => seq("layout", field("name", $._name), "{", repeat(choice(seq($.field, optional(",")), $.says)), "}"),
    field: ($) => seq(field("type", $.type), field("name", $._name)),
    says: ($) => prec(1, seq("says", $.text)),
    type: ($) => $._name,

    file_layout: ($) => seq("file", "layout", field("name", $._name), "{", repeat(seq(choice($.file_field, $.skip), optional(","))), "}"),
    file_field: ($) => seq(optional($.number), field("type", $.type), field("name", $._name), optional(seq("=", optional("-"), choice($.number, $.text)))),
    skip: ($) => prec(1, seq("skip", $.number)),

    memory: ($) => seq("memory", optional(field("life", $._name)), "{", repeat($.group), "}"),
    group: ($) => seq(field("name", $._name), "=", optional(seq(choice("room", "inbox"), "for")), optional($.number), field("type", $.type), optional($.round), repeat(seq(",", $.way))),
    way: ($) => choice(seq(choice("packed", "touching", "named", "near"), "by", $._name, repeat(seq("and", $._name))), seq("on", "gpu")),

    constant: ($) => seq("constant", field("name", $._name), "=", choice(seq(optional("-"), $.number), $.call)),
    table: ($) => seq("table", field("name", $._name), "of", field("type", $.type), optional(seq(",", $.way)), field("body", $.block)),
    contract: ($) => seq("contract", "{", repeat(choice(seq(choice("shows", "told", "announces", "uses"), list($._name)), $.promise)), "}"),
    promise: ($) => prec.right(seq("promises", repeat1($._part))),
    outside: ($) => seq("outside", field("name", $._name), "{", repeat($.signature), "}"),

    signature: ($) => seq("def", field("name", $._name), $.parameters, optional(seq("->", field("returns", $.type)))),
    parameters: ($) => seq("(", optional(list($.parameter)), ")"),
    parameter: ($) => seq(optional("many"), field("type", $.type), field("name", $._name)),
    function: ($) => seq($.signature, field("body", $.block)),
    story: ($) => seq("story", field("name", $._name), $.parameters, field("body", $.block)),
    rule: ($) => seq("when", field("name", $.when_what), field("body", $.block)),       // when told jump as it { }
    when_what: ($) => repeat1($._part),

    // In a function

    block: ($) => seq("{", repeat(choice($._part, $.block)), "}"),
    round: ($) => seq("(", repeat($._part), ")"),
    _part: ($) => choice($.assign, $.path, $.call, $.keyword, $.number, $.text, $.boolean, $.operator, ",", $.round, $.behind),
    assign: ($) => seq(field("left", choice($.path, ...SOFT.map((word) => alias(word, $.word)))), "="),
    rate: () => "'",                                                                   // place' = speed: how fast it changes
    keyword: ($) => prec(-1, choice(...SOFT, ...HARD, "of")),
    operator: () => choice("+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!="),
    path: ($) => prec.right(choice(
      seq(choice(alias($.identifier, $.word), ...PLACES.filter((one) => one !== "of").map((word) => alias(word, $.word))), repeat($._dot), optional($.rate)),
      seq(choice(...SOFT.map((word) => alias(word, $.word))), repeat1($._dot)))),
    behind: ($) => prec.right(repeat1($._dot)),                                         // way(v).x
    _dot: ($) => seq(".", choice(alias($._any, $.member), $.index)),
    _any: ($) => choice($._name, ...names($, [...HARD, ...ALWAYS])),
    call: ($) => prec(1, seq(field("function", choice($.path, $.behind)), $.round)),
  },
});
