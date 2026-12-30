(layout "layout" @context name: (_) @name) @item
(file_layout "file" @context "layout" @context name: (_) @name) @item
(field type: (_) @context name: (_) @name) @item
(memory "memory" @name life: (_)? @context) @item
(group name: (_) @name "=" @context type: (_) @context) @item
(constant "constant" @context name: (_) @name) @item
(table "table" @context name: (_) @name) @item
(contract "contract" @name) @item
(outside "outside" @context name: (_) @name) @item
(outside (signature "def" @context name: (_) @name) @item)
(function (signature "def" @context name: (_) @name)) @item
(story "story" @context name: (_) @name) @item
(rule "when" @context name: (_) @name) @item
