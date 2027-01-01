m = 1; c = 1; k = 10;
A = [0 1; -k/m -c/m]; B = [0; 1/m]; C = [1 0]; D = 0;
K = lqr(A, B, diag([10000 1]), 0.01)
Acl = A - B*K;
N = -1 / (C / Acl * B);
stepinfo(ss(Acl, B*N, C, D) * 0.01)
s = tf('s');
G = 1 / (m*s^2 + c*s + k);
P = pid(300, 500, 30);
stepinfo(feedback(P*G, 1) * 0.01)
