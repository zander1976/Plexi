#pragma once
enum { _SC_NPROCESSORS_ONLN };
long sysconf(int what);
int usleep(unsigned microseconds);
