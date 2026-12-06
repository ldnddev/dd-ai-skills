# ffmpeg recipes

Owner: Vor Loom (`dd-capture-review`). Local files only. Only `ffmpeg` and `ffprobe` (already on the box) and standard shell tools. These were run on a synthetic 1240×558 60 fps clip on the box and behave as written. Change `IN`, `EV` and the numbers for the real capture.

```bash
IN=capture.mp4                 # the raw capture, never modified
EV=evidence/<ticket>-<name>    # new evidence folder for everything below
mkdir -p "$EV"
```

Use `-n` (never overwrite) on commands that write into the evidence folder, so an earlier result is not replaced by accident.

## Probe

```bash
# size, pixel format, nominal and average frame rate, frame count
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_frames \
  -of default=nw=1 "$IN"

# variable frame rate check: smallest and largest gap between frames, in seconds
ffprobe -v error -select_streams v:0 -show_entries frame=pts_time -of csv=p=0 "$IN" \
  | awk 'NR>1{d=$1-p; if(d>mx)mx=d; if(mn==""||d<mn)mn=d} {p=$1} END{printf "min dt %.5f  max dt %.5f\n",mn,mx}'
```

At a constant 60 fps both gaps are about 0.01667 s. A larger maximum means dropped or duplicated frames; judge timing from the log (C5), not from the clip. `nb_frames` can read `N/A` for some containers; count from the extracted files instead.

## Extract at native scale (1 px = 1 lp)

```bash
# every frame of a window, no resize, no frame dropping or duplicating
ffmpeg -n -ss 0.5 -t 2.0 -i "$IN" -fps_mode passthrough -start_number 0 "$EV/f_%05d.png"

# one frame by number from the start of the clip
ffmpeg -n -i "$IN" -vf "select='eq(n,60)'" -frames:v 1 "$EV/frame_60.png"
```

- Do not add `scale`, `-r` or `fps=` here. They resample the clip.
- `-fps_mode passthrough` keeps one PNG per source frame. Frame numbers in file names then match the `n` of the clip, offset by `-start_number` and by `-ss`. Note the offset in the report.
- A window is enough. A full clip at 60 fps is thousands of PNGs.

## Crop (native) and enlarge (to look only)

```bash
# native crop: width:height:x:y, in capture pixels. This is the measuring copy.
ffmpeg -n -i "$EV/f_00060.png" -vf "crop=160:120:100:200" "$EV/f_00060_crop_1x.png"

# nearest-neighbour 2x or 4x of the same crop: for the eye only
ffmpeg -n -i "$EV/f_00060_crop_1x.png" -vf "scale=iw*2:ih*2:flags=neighbor" "$EV/f_00060_crop_2x.png"
```

Always keep the native crop next to the enlarged one. Measure on the native crop. The default scaler is smooth and invents pixels, so `flags=neighbor` is required for enlargement. Pixel counts on an enlarged image divide by the factor.

## Sample a pixel (contrast and colour)

```bash
# R G B of one pixel from a PNG frame
ffmpeg -v error -i "$EV/f_00060.png" -vf "crop=1:1:5:5" -f rawvideo -pix_fmt rgb24 - | od -An -tu1

# same from the video: convert to RGB BEFORE the 1x1 crop. On yuv420p a 1x1 crop fails.
ffmpeg -v error -i "$IN" -vf "format=rgb24,crop=1:1:5:5" -frames:v 1 -f rawvideo -pix_fmt rgb24 - | od -An -tu1
```

The numbers are decimal R G B. Convert to hex for dd_wcag. Lossy video shifts values by a few levels (a flat `#343824` read back as 52 55 35 instead of 52 56 36 on a test clip). Sample the middle of flat areas, not edges, and prefer a PNG capture when contrast is the point.

## Contact sheet (to find the moment)

```bash
# every 6th frame of a window, tiled 4 across and 3 down, at native size
ffmpeg -n -ss 0.5 -t 1.5 -i "$IN" -vf "select='not(mod(n,6))',tile=4x3" -frames:v 1 "$EV/sheet.png"
```

A sheet of native frames is large. Use it to choose frame numbers, then extract and judge those frames natively. Do not judge size or position from a viewer that scales it down.

## Frame numbers on a clip (to point at a frame)

```bash
ffmpeg -n -i "$IN" -vf "drawtext=text='%{n}':x=8:y=8:fontcolor=white:box=1:boxcolor=black" "$EV/numbered.mp4"
```

For discussion only. The burned-in number covers pixels, so never measure from the numbered copy.

## Overlay check (is it really the effect?)

Compare a frame with the effect against the same frame from a take with the effect off (same build, same seed, aligned):

```bash
ffmpeg -n -i "$EV/with_effect.png" -i "$EV/without_effect.png" \
  -filter_complex "[0:v][1:v]blend=all_mode=difference,format=gray" "$EV/effect_diff.png"
```

What shows in the difference image is the effect. Anything that is in both takes (for example wave foam, shoreline, cloud shadow) is background and does not show. A fully black result means the two frames are the same, so check that the frames were aligned and that the effect was on.

## Side-by-side from aligned starts

See `ab-alignment.md` for the trim and `hstack` command.
