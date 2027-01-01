#include <cmath>
#include <cstdio>
#include <vector>
#include <unordered_map>
struct Ball { float x, y, vx, vy; };
const int N = 1000; const float W = 200, H = 120, R = 0.5f, G = -9.81f, DT = 1.0f / 60;
float rnd(unsigned& s) { s = s * 1664525u + 1013904223u; return (s >> 8) / 16777216.0f; }
float energy(const Ball& b) { return 0.5f * (b.vx * b.vx + b.vy * b.vy) - G * b.y; }
void collide(Ball& a, Ball& b) {
    float dx = a.x - b.x, dy = a.y - b.y, d = std::sqrt(dx * dx + dy * dy);
    if (d >= 2 * R || d == 0) return;
    float nx = dx / d, ny = dy / d, closing = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny;
    if (closing >= 0) return;
    a.vx -= closing * nx; a.vy -= closing * ny; b.vx += closing * nx; b.vy += closing * ny;
}
int main() {
    std::vector<Ball> balls(N); unsigned s = 7;
    for (auto& b : balls) b = {rnd(s) * W, rnd(s) * H, rnd(s) * 20 - 10, rnd(s) * 20 - 10};
    for (int f = 0; f < 300; f++) {
        std::unordered_multimap<long, int> grid;
        for (int i = 0; i < N; i++) grid.insert({long(balls[i].x) * 100000 + long(balls[i].y), i});
        for (int i = 0; i < N; i++)
            for (int gx = -1; gx <= 1; gx++) for (int gy = -1; gy <= 1; gy++) {
                auto r = grid.equal_range((long(balls[i].x) + gx) * 100000 + long(balls[i].y) + gy);
                for (auto it = r.first; it != r.second; ++it) if (it->second > i) collide(balls[i], balls[it->second]);
            }
        for (auto& b : balls) {
            b.vy += G * DT; b.x += b.vx * DT; b.y += b.vy * DT;
            if (b.x < R && b.vx < 0) b.vx = -b.vx;
            if (b.x > W - R && b.vx > 0) b.vx = -b.vx;
            if (b.y < R && b.vy < 0) b.vy = -b.vy;
            if (b.y > H - R && b.vy > 0) b.vy = -b.vy;
        }
        if (f % 60 == 0 || f == 299) {
            float e = 0; int low = 0;
            for (auto& b : balls) { e += energy(b); low += b.y < 10; }
            std::printf("frame %d: energy per ball %.2f, below 10 m %d\n", f, e / N, low);
        }
    }
}
