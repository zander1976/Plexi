import torch, torch.nn.functional as F
torch.manual_seed(3)
B, T, D = 16, 8, 8
x = torch.rand(B, T, D) * 2 - 1
mask = torch.tril(torch.ones(T, T))
want = (mask @ x) / mask.sum(1, keepdim=True)
wq, wk, wv = [torch.nn.Parameter((torch.rand(D, D) - 0.5) * 0.5) for _ in range(3)]
opt = torch.optim.Adam([wq, wk, wv], lr=0.01)
for step in range(1, 601):
    q, k, v = x @ wq, x @ wk, x @ wv
    a = (q @ k.transpose(-1, -2) / D ** 0.5).masked_fill(mask == 0, float("-inf")).softmax(-1)
    loss = F.mse_loss(a @ v, want)
    opt.zero_grad(); loss.backward(); opt.step()
    if step % 200 == 0: print(step, loss.item())
