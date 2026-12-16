"""Draws the shuffle / repeat icons (100x100, white on transparent) used in Now Playing.
The app tints them to the theme colour. Run with the venv python from the repo root."""
from PIL import Image, ImageDraw

W = 12  # stroke width


def canvas():
    img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def arrow_right(d, x, y, size=16):
    d.polygon([(x - size, y - size), (x + 4, y), (x - size, y + size)], fill="white")


def shuffle():
    img, d = canvas()
    d.line([(6, 28), (34, 28), (64, 72), (80, 72)], fill="white", width=W, joint="curve")
    d.line([(6, 72), (34, 72), (64, 28), (80, 28)], fill="white", width=W, joint="curve")
    arrow_right(d, 92, 28)
    arrow_right(d, 92, 72)
    return img


def repeat(one=False):
    img, d = canvas()
    d.rounded_rectangle([10, 24, 88, 78], radius=22, outline="white", width=W)
    d.rectangle([56, 14, 70, 36], fill=(0, 0, 0, 0))          # gap for the arrowhead
    arrow_right(d, 74, 30, size=14)
    if one:
        # Big "1" badge next to the loop so it survives scaling down to ~15 px.
        img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([4, 30, 62, 74], radius=16, outline="white", width=10)
        d.rectangle([34, 22, 46, 38], fill=(0, 0, 0, 0))
        arrow_right(d, 48, 30, size=12)
        d.line([(84, 18), (84, 86)], fill="white", width=16)
        d.line([(70, 32), (84, 18)], fill="white", width=12)
    return img


def bluetooth():
    img, d = canvas()
    d.line([(50, 6), (50, 94)], fill="white", width=11)
    d.line([(24, 28), (74, 70), (50, 92)], fill="white", width=11, joint="curve")
    d.line([(24, 72), (74, 30), (50, 8)], fill="white", width=11, joint="curve")
    return img


if __name__ == "__main__":
    shuffle().save("images/pod_shuffle.png")
    repeat().save("images/pod_repeat.png")
    repeat(one=True).save("images/pod_repeat_one.png")
    bluetooth().save("images/pod_bluetooth.png")
    print("written: images/pod_shuffle.png, pod_repeat.png, pod_repeat_one.png, pod_bluetooth.png")
