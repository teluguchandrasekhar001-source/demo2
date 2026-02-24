import math
def isPrime(n: int) -> bool:
    if n<=1:
        return False
    else:
        for i in range(2,int(math.sqrt(n)+1)):
            if n%i==0:
                return False
        return True
    
    pass

# Read input
n = int(input())
print(isPrime(n))