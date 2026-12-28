
/* vec4 and mat4. A mat4 is four columns: right, up, back and place. The fourth number of each column comes right after it. */
MAYBE static inline vec4 vec4_add(vec4 a, vec4 b) { return (vec4){a.x + b.x, a.y + b.y, a.z + b.z, a.w + b.w}; }
MAYBE static inline vec4 vec4_sub(vec4 a, vec4 b) { return (vec4){a.x - b.x, a.y - b.y, a.z - b.z, a.w - b.w}; }
MAYBE static inline vec4 vec4_scale(vec4 a, float s) { return (vec4){a.x * s, a.y * s, a.z * s, a.w * s}; }
MAYBE static inline vec4 vec4_divide(vec4 a, float s) { return (vec4){a.x / s, a.y / s, a.z / s, a.w / s}; }
MAYBE static inline vec4 vec4_of_(vec3 a, float w) { return (vec4){a.x, a.y, a.z, w}; }
MAYBE static inline vec3 vec3_of_(vec4 a) { return (vec3){a.x, a.y, a.z}; }

MAYBE static inline mat4 mat4_of_(vec4 a, vec4 b, vec4 c, vec4 d)
{
    return (mat4){{a.x, a.y, a.z}, a.w, {b.x, b.y, b.z}, b.w, {c.x, c.y, c.z}, c.w, {d.x, d.y, d.z}, d.w};
}

/* A point, so its fourth number is 1. What a lens needs is in the fourth number of the answer, and that is only in a vec4. */
MAYBE static inline vec3 mat4_vec3_(mat4 m, vec3 v)
{
    return (vec3){m.right.x * v.x + m.up.x * v.y + m.back.x * v.z + m.place.x,
                  m.right.y * v.x + m.up.y * v.y + m.back.y * v.z + m.place.y,
                  m.right.z * v.x + m.up.z * v.y + m.back.z * v.z + m.place.z};
}

MAYBE static inline vec4 mat4_vec4_(mat4 m, vec4 v)
{
    return (vec4){m.right.x * v.x + m.up.x * v.y + m.back.x * v.z + m.place.x * v.w,
                  m.right.y * v.x + m.up.y * v.y + m.back.y * v.z + m.place.y * v.w,
                  m.right.z * v.x + m.up.z * v.y + m.back.z * v.z + m.place.z * v.w,
                  m.right_w * v.x + m.up_w * v.y + m.back_w * v.z + m.place_w * v.w};
}

MAYBE static inline mat4 mat4_mat4_(mat4 m, mat4 n)
{
    return mat4_of_(mat4_vec4_(m, vec4_of_(n.right, n.right_w)), mat4_vec4_(m, vec4_of_(n.up, n.up_w)),
                    mat4_vec4_(m, vec4_of_(n.back, n.back_w)), mat4_vec4_(m, vec4_of_(n.place, n.place_w)));
}

/* m.i, m.i.j and v.i, and what they are after one of them changed */

MAYBE static _Noreturn void no_part_(int32_t at, const char *kind, int32_t count, const char *where)
{
    char words[100];
    snprintf(words, sizeof words, "a %s has no part %d, the last one is %d", kind, at, count - 1);
    broken_(where, words, &(told_){0});
}

MAYBE static inline float vec3_part_(vec3 v, int32_t at, const char *where)
{
    switch (at) {
    case 0: return v.x;
    case 1: return v.y;
    case 2: return v.z;
    default: no_part_(at, "vec3", 3, where);
    }
}

MAYBE static inline float vec4_part_(vec4 v, int32_t at, const char *where)
{
    switch (at) {
    case 0: return v.x;
    case 1: return v.y;
    case 2: return v.z;
    case 3: return v.w;
    default: no_part_(at, "vec4", 4, where);
    }
}

MAYBE static inline vec4 mat4_part_(mat4 m, int32_t at, const char *where)
{
    switch (at) {
    case 0: return vec4_of_(m.right, m.right_w);
    case 1: return vec4_of_(m.up, m.up_w);
    case 2: return vec4_of_(m.back, m.back_w);
    case 3: return vec4_of_(m.place, m.place_w);
    default: no_part_(at, "mat4", 4, where);
    }
}

MAYBE static inline vec3 vec3_with_(vec3 v, int32_t at, float x, const char *where)
{
    switch (at) {
    case 0: v.x = x; return v;
    case 1: v.y = x; return v;
    case 2: v.z = x; return v;
    default: no_part_(at, "vec3", 3, where);
    }
}

MAYBE static inline vec4 vec4_with_(vec4 v, int32_t at, float x, const char *where)
{
    switch (at) {
    case 0: v.x = x; return v;
    case 1: v.y = x; return v;
    case 2: v.z = x; return v;
    case 3: v.w = x; return v;
    default: no_part_(at, "vec4", 4, where);
    }
}

MAYBE static inline mat4 mat4_with_(mat4 m, int32_t at, vec4 v, const char *where)
{
    switch (at) {
    case 0: m.right = vec3_of_(v); m.right_w = v.w; return m;
    case 1: m.up = vec3_of_(v); m.up_w = v.w; return m;
    case 2: m.back = vec3_of_(v); m.back_w = v.w; return m;
    case 3: m.place = vec3_of_(v); m.place_w = v.w; return m;
    default: no_part_(at, "mat4", 4, where);
    }
}
