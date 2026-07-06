import argparse
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


class C:
    BOLD = "\033[1m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    BLUE = "\033[34m"
    RESET = "\033[0m"


def info(message):
    print(f"{C.BLUE}▶{C.RESET} {message}")


def ok(message):
    print(f"{C.GREEN}✓{C.RESET} {message}")


def warn(message):
    print(f"{C.YELLOW}⚠{C.RESET} {message}")


def fail(message):
    print(f"{C.RED}✗ {message}{C.RESET}")


def parse_args():
    parser = argparse.ArgumentParser(description="Interactive one-click KFS auto-annotation runner.")
    parser.add_argument("--dataset-dir", type=Path, default=None, help="RGB-D dataset root containing rgb/, depth/, cam_K.txt.")
    parser.add_argument("--mesh-file", type=Path, default=PROJECT_ROOT / "kfs_model.obj", help="Mesh file path.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "segmentation_dataset_delivery", help="YOLO-seg output directory.")
    parser.add_argument("--class-id", type=int, default=8, help="YOLO class id.")
    parser.add_argument("--debug-dir", type=Path, default=None, help="FoundationPose debug/output directory.")
    parser.add_argument("--first-frame", default="000000", help="First frame id for mask drawing.")
    parser.add_argument("--debug", type=int, default=1, help="FoundationPose debug level.")
    parser.add_argument("--est-refine-iter", type=int, default=5, help="FoundationPose registration refine iterations.")
    parser.add_argument("--track-refine-iter", type=int, default=2, help="FoundationPose tracking refine iterations.")
    parser.add_argument("--redo-mask", action="store_true", help="Redraw first-frame mask even if it exists.")
    parser.add_argument("--overwrite", action="store_true", help="Allow replacing generated debug/output files after confirmation, or automatically with --yes.")
    parser.add_argument("--yes", action="store_true", help="Assume yes for non-GUI prompts.")
    parser.add_argument("--dry-run", action="store_true", help="Print planned commands and exit without running them.")
    parser.add_argument("--cleanup-debug", action="store_true", help="Offer/remove optional visualization files after success.")
    parser.add_argument("--keep-debug", action="store_true", help="Keep all debug and visualization files.")
    parser.add_argument("--vis-every", type=int, default=50, help="Write visual check every N frames. Use 0 to disable.")
    parser.add_argument("--no-vis", action="store_true", help="Disable visual check images.")
    return parser.parse_args()


def ask_text(prompt, default=None):
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or default


def ask_yes_no(prompt, default=False, assume_yes=False):
    if assume_yes:
        print(f"{prompt} -> yes")
        return True
    suffix = "[Y/n]" if default else "[y/N]"
    value = input(f"{prompt} {suffix}: ").strip().lower()
    if not value:
        return default
    return value in ("y", "yes", "是", "好")


def resolve_path(path):
    return Path(path).expanduser().resolve()


def count_images(directory):
    if not directory.exists():
        return 0
    count = 0
    for ext in ("*.png", "*.jpg", "*.jpeg"):
        count += len(list(directory.glob(ext)))
    return count


def validate_dataset(dataset_dir, first_frame):
    rgb_dir = dataset_dir / "rgb"
    depth_dir = dataset_dir / "depth"
    cam_k = dataset_dir / "cam_K.txt"
    first_rgb = rgb_dir / f"{first_frame}.png"
    first_depth = depth_dir / f"{first_frame}.png"
    mask = dataset_dir / "masks" / f"{first_frame}.png"

    errors = []
    if not rgb_dir.is_dir():
        errors.append(f"缺少 rgb/ 目录: {rgb_dir}")
    if not depth_dir.is_dir():
        errors.append(f"缺少 depth/ 目录: {depth_dir}")
    if not cam_k.exists():
        errors.append(f"缺少 cam_K.txt: {cam_k}")
    if not first_rgb.exists():
        errors.append(f"缺少第一帧 RGB: {first_rgb}")
    if not first_depth.exists():
        errors.append(f"缺少第一帧 depth: {first_depth}")

    return {
        "rgb_dir": rgb_dir,
        "depth_dir": depth_dir,
        "cam_k": cam_k,
        "first_rgb": first_rgb,
        "first_depth": first_depth,
        "mask": mask,
        "rgb_count": count_images(rgb_dir),
        "depth_count": count_images(depth_dir),
        "errors": errors,
    }


def run_command(command, dry_run=False):
    print("\n" + C.BOLD + "$ " + " ".join(str(part) for part in command) + C.RESET)
    if dry_run:
        return
    subprocess.run([str(part) for part in command], check=True, cwd=str(PROJECT_ROOT))


def remove_path(path):
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def clean_optional_files(debug_dir, output_dir, assume_yes=False, dry_run=False):
    targets = [
        debug_dir / "track_vis",
        debug_dir / "model_tf.obj",
        debug_dir / "scene_complete.ply",
        output_dir / "vis_check",
    ]
    existing = [target for target in targets if target.exists()]
    if not existing:
        ok("没有需要清理的可选调试文件。")
        return

    print("\n可安全清理的多余文件/目录：")
    for target in existing:
        print(f"  - {target}")
    print("将保留原始 rgb/depth、cam_K.txt、第一帧 mask、pose 文件、最终 images/ 和 labels/。")

    if not ask_yes_no("是否清理这些可选调试文件？", default=False, assume_yes=assume_yes):
        return
    for target in existing:
        info(f"删除 {target}")
        if not dry_run:
            remove_path(target)
    ok("清理完成。")


def ensure_overwrite_target(path, name, args):
    if not path.exists():
        return
    warn(f"{name} 已存在: {path}")
    if args.overwrite:
        default = True
    else:
        default = False
    if not ask_yes_no(f"确认允许本次流程重写 {name} 中的生成内容？", default=default, assume_yes=args.yes):
        raise RuntimeError(f"用户取消覆盖 {name}。")


def main():
    args = parse_args()
    print(f"\n{C.BOLD}FoundationPose KFS 一键交互式自动标注{C.RESET}\n")

    dataset_dir = args.dataset_dir
    if dataset_dir is None:
        dataset_dir = Path(ask_text("请输入 RGB-D 数据集目录", "my_d455_dataset"))
    dataset_dir = resolve_path(dataset_dir)

    mesh_file = resolve_path(args.mesh_file)
    output_dir = resolve_path(args.output_dir)
    debug_dir = resolve_path(args.debug_dir) if args.debug_dir else PROJECT_ROOT / "runs" / dataset_dir.name / "debug"
    debug_dir = resolve_path(debug_dir)
    vis_every = 0 if args.no_vis else args.vis_every

    summary = validate_dataset(dataset_dir, args.first_frame)
    print("[1/5] 数据集检查")
    print(f"  数据集: {dataset_dir}")
    print(f"  RGB 数量: {summary['rgb_count']}")
    print(f"  Depth 数量: {summary['depth_count']}")
    print(f"  cam_K.txt: {'存在' if summary['cam_k'].exists() else '缺失'}")
    print(f"  第一帧 mask: {'存在' if summary['mask'].exists() else '未生成'}")

    if summary["errors"]:
        for error in summary["errors"]:
            fail(error)
        raise SystemExit(1)
    if not mesh_file.exists():
        fail(f"找不到 mesh 文件: {mesh_file}")
        raise SystemExit(1)

    print("\n[2/5] 本次运行配置")
    print(f"  Mesh: {mesh_file}")
    print(f"  Debug: {debug_dir}")
    print(f"  YOLO 输出: {output_dir}")
    print(f"  Class ID: {args.class_id}")
    print(f"  Visual check interval: {vis_every}")

    ensure_overwrite_target(debug_dir, "debug 目录", args)
    ensure_overwrite_target(output_dir, "YOLO 输出目录", args)

    if args.dry_run:
        warn("dry-run 模式：只打印将执行的命令，不修改文件。")

    should_draw_mask = args.redo_mask or not summary["mask"].exists()
    if summary["mask"].exists() and not args.redo_mask:
        should_draw_mask = ask_yes_no("检测到第一帧 mask 已存在，是否重画？", default=False, assume_yes=False)

    if should_draw_mask:
        mask_cmd = [
            sys.executable,
            PROJECT_ROOT / "kfs_draw_first_frame_mask.py",
            "--dataset-dir",
            dataset_dir,
            "--frame-id",
            args.first_frame,
            "--overwrite",
        ]
        print("\n[3/5] 第一帧 Mask 标注")
        run_command(mask_cmd, dry_run=args.dry_run)
    else:
        print("\n[3/5] 第一帧 Mask 标注")
        ok(f"复用已有 mask: {summary['mask']}")

    track_cmd = [
        sys.executable,
        PROJECT_ROOT / "run_demo.py",
        "--mesh_file",
        mesh_file,
        "--test_scene_dir",
        dataset_dir,
        "--debug_dir",
        debug_dir,
        "--debug",
        args.debug,
        "--est_refine_iter",
        args.est_refine_iter,
        "--track_refine_iter",
        args.track_refine_iter,
    ]
    print("\n[4/5] FoundationPose 追踪")
    run_command(track_cmd, dry_run=args.dry_run)

    label_cmd = [
        sys.executable,
        PROJECT_ROOT / "kfs_generate_yolo_seg_labels.py",
        "--mesh-file",
        mesh_file,
        "--dataset-dir",
        dataset_dir,
        "--pose-dir",
        debug_dir / "ob_in_cam",
        "--output-dir",
        output_dir,
        "--class-id",
        args.class_id,
        "--vis-every",
        vis_every,
        "--clean-output",
    ]
    print("\n[5/5] 生成 YOLO-seg 标签")
    run_command(label_cmd, dry_run=args.dry_run)

    if args.cleanup_debug and not args.keep_debug:
        clean_optional_files(debug_dir, output_dir, assume_yes=args.yes, dry_run=args.dry_run)
    elif not args.keep_debug and not args.dry_run:
        clean_optional_files(debug_dir, output_dir, assume_yes=False, dry_run=False)

    print(f"\n{C.GREEN}🎉 一键自动标注流程完成！{C.RESET}")
    print(f"YOLO 图片: {output_dir / 'images'}")
    print(f"YOLO 标签: {output_dir / 'labels'}")
    print(f"Pose 文件: {debug_dir / 'ob_in_cam'}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        fail(f"阶段执行失败，退出码: {exc.returncode}")
        print("失败命令：", " ".join(str(part) for part in exc.cmd))
        raise SystemExit(exc.returncode)
    except KeyboardInterrupt:
        warn("用户中断。")
        raise SystemExit(130)
