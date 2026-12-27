/* The same program written by hand in C, packed by item. This is what we compare against. */
#include "enemy.h"

static _Alignas(64) enemy living[COUNT];
static int32_t count = COUNT;

enemy enemy_living_get(int32_t i)
{
    return (enemy){living[i].position, living[i].velocity, living[i].health};
}

void enemy_living_put(int32_t i, enemy e)
{
    living[i].position = e.position;
    living[i].velocity = e.velocity;
    living[i].health = e.health;
}

int32_t enemy_living_count(void)
{
    return count;
}

void enemy_move(float dt)
{
    for (int32_t i = 0; i < count; i++) {
        living[i].position.x += living[i].velocity.x * dt;
        living[i].position.y += living[i].velocity.y * dt;
        living[i].position.z += living[i].velocity.z * dt;
    }
}

void enemy_burn(int32_t amount)
{
    for (int32_t i = 0; i < count; i++) {
        living[i].health -= amount;
    }
}

void enemy_bury(void)
{
    int32_t kept = 0;
    for (int32_t i = 0; i < count; i++) {
        if (living[i].health > 0) {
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
        total += living[i].health;
    }
    return total;
}

void enemy_update(float dt)
{
    enemy_move(dt);
    enemy_burn(1);
    enemy_bury();
}
