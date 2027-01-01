import copy, torch, torch.nn as nn
B, C, W = 64, 16, 8
def bumps(step):
    g = torch.Generator().manual_seed(step)
    at = 2 + torch.randint(0, 12, (B, 1, 1), generator=g)
    way = torch.randint(0, 2, (B, 1, 1), generator=g) * 2 - 1
    c = torch.arange(C).view(1, 1, C); k = torch.arange(3).view(1, 3, 1)
    return torch.exp(-((c - (at + way * k)) ** 2) / 2.0)
student = nn.Sequential(nn.Linear(C, W, bias=False), nn.Tanh())
teacher = copy.deepcopy(student).requires_grad_(False)
guesser = nn.Linear(2 * W, W, bias=False)
opt = torch.optim.Adam([*student.parameters(), *guesser.parameters()], lr=3e-3)
for step in range(1, 1501):
    f = bumps(step)
    h = student(f[:, :2])
    with torch.no_grad(): target = teacher(f[:, 2])
    spread = torch.sqrt(h[:, 1].var(0) + 1e-4)
    loss = ((guesser(h.flatten(1)) - target) ** 2).mean() + torch.relu(1 - spread).mean()
    opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        for t, s in zip(teacher.parameters(), student.parameters()): t.mul_(0.99).add_(0.01 * s)
    if step % 500 == 0: print(step, loss.item())
