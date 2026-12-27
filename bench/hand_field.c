/* The same program written by hand in C, packed by field. This is what we compare against. */
#include "enemy.h"

static _Alignas(64) struct { vec3 position[COUNT]; vec3 velocity[COUNT]; int32_t health[COUNT]; } living;
static int32_t count = COUNT;

enemy enemy_living_get(int32_t i)
{
    return (enemy){living.position[i], living.velocity[i], living.health[i]};
}

void enemy_living_put(int32_t i, enemy e)
{
    living.position[i] = e.position;
    living.velocity[i] = e.velocity;
    living.health[i] = e.health;
}

int32_t enemy_living_count(void)
{
    return count;
}

void enemy_move(float dt)
{
    for (int32_t i = 0; i < count; i++) {
        living.position[i].x += living.velocity[i].x * dt;
        living.position[i].y += living.velocity[i].y * dt;
        living.position[i].z += living.velocity[i].z * dt;
    }
}

void enemy_burn(int32_t amount)
{
    for (int32_t i = 0; i < count; i++) {
        living.health[i] -= amount;
    }
}

void enemy_bury(void)
{
    int32_t kept = 0;
    for (int32_t i = 0; i < count; i++) {
        if (living.health[i] > 0) {
            if (kept != i) {
                enemy_living_put(kept, enemy_living_get(i));
            }
            kept++;
        }
    }
    count = kept;
}

int32_t enemy_total_health(void)
{
    int32_t total = 0;
    for (int32_t i = 0; i < count; i++) {
        total += living.health[i];
    }
    return total;
}

void enemy_update(float dt)
{
    enemy_move(dt);
    enemy_burn(1);
    enemy_bury();
}
