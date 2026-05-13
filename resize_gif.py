import argparse

from src import load

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Crop GIF")
    
    parser.add_argument("--input", type=str, help="đường dẫn đến gif / video")
    parser.add_argument("--output", type=str, help="Tên file output (sẽ được ép kiểu mp4)")
    args = parser.parse_args()
    
    width=int(input("Nhập width: "))
    height = int(input("Nhập height: "))
    x=int(input("Nhập x: "))
    y=int(input("Nhâp y: "))

    print(f"Running với file đầu vào {args.input}")
    load.crop_gif_module(args.input, args.output, width, height, x, y)