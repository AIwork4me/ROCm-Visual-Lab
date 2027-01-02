"""Reproduce the numerical teaching examples. Uses assumed inputs, no model or benchmark."""
from math import exp, isclose


def sampling(scores, temperature):
    if temperature <= 0 or not scores:
        raise ValueError('Provide scores and a positive temperature')
    largest = max(scores)
    weights = [exp((value - largest) / temperature) for value in scores]
    return [v / sum(weights) for v in weights]


def main():
    print('以下均为教学设定。手工指定候选分数，不调用模型。')
    scores = [2.0, 1.0, 0.0]
    for temp in (1.0, 0.5):
        probabilities = sampling(scores, temp)
        assert isclose(sum(probabilities), 1.0)
        print(f'温度 {temp:.1f}', '  '.join(f'{label} {p:.1%}' for label, p in zip('茶水奶',probabilities)))
    assert [round(x*100, 1) for x in sampling(scores, 1.0)] == [66.5,24.5,9.0]
    assert [round(x*100, 1) for x in sampling(scores, 0.5)] == [86.7,11.7,1.6]
    print('同一输出，假设首段之后逐个匀速送达。')
    for n in (10,31,100):
        a,b = .5+(n-1)/10, 2.5+(n-1)/30
        assert (n<31 and a<b) or (n==31 and a==b) or (n>31 and b<a)
        print(f'{n} 个 token  左 {a:.1f} 秒  右 {b:.1f} 秒')
    print('华氏零度的摄氏换算。此处用 Python 演示向零截断和保留一位小数。')
    value = 5*(0-32)/9
    print(f'整数 {int(value)}  一位小数 {value:.1f}')
    assert int(value)==-17 and round(value,1)==-17.8


if __name__ == '__main__':
    main()
