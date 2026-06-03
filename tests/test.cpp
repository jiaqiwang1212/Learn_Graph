#include<stdio.h>
extern int global;
void bar(int &param);

int foo(int arg){
    int local = arg + 3;

    if(global > 0)
        bar(local);
    return local;
}