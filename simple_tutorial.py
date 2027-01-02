"""Original, uncluttered vector drawing tutorials, with a visibly animated finish.

Each motif uses authored organic Bezier outlines, not automated texture tracing.
No network requests, paid APIs, or external artwork.
"""
from dataclasses import dataclass
from pathlib import Path
import argparse, json, math, random, subprocess, re
import numpy as np
import cv2
from PIL import ImageColor
from PIL import Image, ImageDraw, ImageFont

W,H,FPS=1080,1920,30
PAPER="#faf8f2"
INK="#283c47"
AW,AH=960,760
ORIGIN=((W-AW)//2,(H-AH)//2)
TAU=math.tau

@dataclass
class Part:
    name: str
    path: str
    stage: int
    fill: str|None=None
    group: str="body"
    width: int=5

def P(name,path,stage,fill=None,group="body",width=5):
    return Part(name,path,stage,fill,group,width)

def sample_path(path):
    tokens=re.findall(r"[MCQLZ]|[-+]?(?:\d*\.\d+|\d+)",path)
    pts=[];i=0;current=None;first=None
    def xy():
        nonlocal i
        q=np.array([float(tokens[i]),float(tokens[i+1])]);i+=2;return q
    while i<len(tokens):
        op=tokens[i];i+=1
        if op=="M":
            current=xy();first=current.copy();pts.append(current)
        elif op=="L":
            q=xy();n=max(2,int(np.linalg.norm(q-current)/2))
            pts.extend(current+(q-current)*t for t in np.linspace(0,1,n)[1:]);current=q
        elif op in ("C","Q"):
            a=current;b=xy();c=xy();d=xy() if op=="C" else c
            length=sum(np.linalg.norm(v-u) for u,v in zip([a,b,c],[b,c,d]))
            for t in np.linspace(0,1,max(5,int(length/2)))[1:]:
                if op=="C": q=(1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
                else:q=(1-t)**2*a+2*(1-t)*t*b+t*t*c
                pts.append(q)
            current=d
        elif op=="Z":
            if np.linalg.norm(current-first)>.001:
                n=max(2,int(np.linalg.norm(current-first)/2))
                pts.extend(current+(first-current)*t for t in np.linspace(0,1,n)[1:])
            current=first
        elif op==" ": continue
        else: raise ValueError(op)
    return np.asarray(pts,dtype=float)

# Every design is an original, hand-authored, recognizable organic silhouette.
# Decorative highlights are revealed during coloring, not fake construction lines.
def whale():
    return [
      P("Far flipper","M 408 475 C 427 474 475 493 496 531 C 513 568 478 583 449 567 C 422 551 401 513 408 475 Z",1,"#348bbc"),
      P("Tail flukes","M 748 300 C 733 277 702 238 714 207 C 740 211 774 238 789 265 C 814 229 853 213 898 187 C 913 182 923 189 918 211 C 907 259 870 293 825 307 C 805 315 789 325 781 339 Z",1,"#49aadb","tail"),
      P("Whale silhouette","M 142 386 C 118 274 173 175 275 149 C 380 121 478 180 557 245 C 616 293 654 329 701 326 C 733 324 752 300 764 270 C 789 283 794 311 787 343 C 770 421 700 481 619 514 C 516 556 385 563 273 523 C 191 495 149 446 142 386 Z",0,"#43b4df"),
      P("Cream underside","M 164 427 C 217 485 306 498 407 495 C 535 491 665 454 752 386 C 719 452 667 491 611 515 C 510 557 385 561 274 523 C 224 506 184 470 164 427 Z",2,"#f0f5ed","body",5),
      P("Near flipper","M 474 429 C 515 432 543 467 573 491 C 604 516 622 545 591 553 C 544 564 487 535 466 492 C 452 466 455 444 474 429 Z",1,"#3298cf","flipper",6),
      P("Mouth","M 184 409 C 215 426 255 431 288 418 C 279 452 248 471 217 460 C 196 453 188 430 184 409 Z",2,"#24354d","body",5),
      P("Tongue","M 208 450 C 218 437 245 436 260 445 C 246 460 226 460 208 450 Z",2,"#ff9eaa","body",0),
      P("Shiny eye","M 272 335 C 273 307 294 290 315 293 C 341 297 351 321 344 345 C 337 370 314 381 293 372 C 278 365 270 351 272 335 Z",2,"#172c48","body",5),
      P("Eye sparkle","M 291 316 C 296 307 312 306 317 316 C 321 328 309 336 301 333 C 292 330 287 324 291 316 Z",2,"#ffffff","body",0),
      P("Cheek","M 353 387 C 370 379 391 386 392 399 C 391 410 365 415 352 403 C 346 398 347 392 353 387 Z",2,"#f3a9b5","body",0),
      P("Belly crease","M 283 511 C 320 526 382 536 428 535",2,None,"body",3),
      P("Belly crease two","M 292 490 C 336 510 386 514 433 513",2,None,"body",3),
      P("Back sheen","M 173 287 C 200 202 264 169 334 171 C 408 175 468 210 515 248 C 438 205 370 189 321 196 C 250 195 208 229 173 287 Z",2,"#91dff0","body",0),
      P("Flipper sheen","M 481 459 C 513 469 546 509 567 520 C 539 514 508 497 481 459 Z",2,"#78ccea","flipper",0),
    ],["Draw the whale's smooth outer body","Draw its flukes and flippers","Add the belly, eyes and smile"]

def turtle():
    return [
      P("Far front flipper","M 550 353 C 575 309 643 265 688 271 C 716 280 710 298 687 322 C 653 357 614 382 572 394 Z",1,"#438e78","back"),
      P("Far rear flipper","M 263 421 C 233 460 198 489 165 471 C 148 457 171 428 194 407 C 213 389 231 383 254 380 Z",1,"#58a889","back"),
      P("Short tail","M 207 410 C 164 393 125 399 110 425 C 145 440 180 436 213 428 Z",1,"#70b8a1"),
      P("Head and neck","M 622 342 C 663 336 686 299 737 282 C 790 263 836 289 845 329 C 855 371 817 403 775 403 C 721 402 699 427 651 442 Z",1,"#70bf9d"),
      P("Domed shell","M 194 400 C 175 319 230 226 332 197 C 458 162 604 203 657 287 C 694 348 677 405 640 440 C 562 499 320 505 213 441 C 201 429 195 415 194 400 Z",0,"#bd9d54"),
      P("Shell rim","M 209 401 C 314 445 515 455 656 390 C 649 422 636 437 610 452 C 495 506 313 493 224 449 C 215 443 207 430 209 401 Z",2,"#e0c37c","body",5),
      P("Rear flipper","M 286 445 C 278 484 240 531 203 534 C 180 527 174 506 190 483 C 214 451 234 429 267 419 Z",1,"#62b597","back"),
      P("Front flipper","M 563 414 C 607 425 615 469 598 504 C 579 543 542 577 504 581 C 481 575 485 553 498 532 C 515 501 522 464 532 438 Z",1,"#65b89b","front"),
      P("Central scute","M 323 247 C 358 219 422 211 469 240 C 502 264 519 318 490 353 C 467 386 406 398 360 376 C 314 355 294 289 323 247 Z",2,"#e7c77c","body",5),
      P("Back shell seam","M 323 247 C 286 249 246 276 229 311 C 239 345 264 375 300 391 L 360 376",2,None,"body",4),
      P("Front shell seam","M 469 240 C 521 236 563 254 590 286 C 608 314 608 343 591 363 L 490 353",2,None,"body",4),
      P("Lower shell seam","M 406 390 Q 405 424 390 442",2,None,"body",4),
      P("Eye","M 770 315 C 786 299 807 315 804 335 C 800 351 778 354 768 341 C 762 332 763 321 770 315 Z",2,"#193746","body",3),
      P("Eye glint","M 776 318 C 781 309 794 311 794 320 C 794 329 780 330 776 318 Z",2,"#ffffff","body",0),
      P("Smile","M 785 367 Q 807 383 828 364",2,None,"body",4),
      P("Shell light","M 252 282 C 310 213 396 201 463 216 C 384 221 318 247 273 290 Z",2,"#f4d999","body",0),
    ],["Draw the domed shell","Add the head, tail and flippers","Draw shell plates and face"]

def snail():
    return [
      P("Soft foot and neck","M 126 493 C 193 464 258 411 334 412 C 470 410 561 448 629 391 C 658 366 650 315 677 282 C 704 247 755 249 784 282 C 813 315 804 358 787 398 C 768 457 723 504 657 522 C 490 554 295 542 162 530 C 135 527 120 515 126 493 Z",0,"#82c6a3"),
      P("Foot line","M 146 515 C 275 529 512 540 645 514",2,None,"body",4),
      P("Shell","M 255 433 C 202 352 212 247 293 188 C 369 130 486 132 563 193 C 646 259 647 368 586 429 C 521 487 360 490 275 450 Z",1,"#e8ad57","shell"),
      P("Shell spiral","M 485 428 C 566 400 586 315 543 248 C 495 177 374 186 323 248 C 275 308 311 391 383 402 C 454 414 516 358 488 300 C 463 254 394 257 375 298 C 359 332 393 362 421 341",1,None,"shell",6),
      P("Shell reflected light","M 273 284 C 288 219 350 176 421 172 C 366 195 318 231 290 286 Z",2,"#fbe0a1","shell",0),
      P("Left feeler","M 693 271 C 678 241 658 213 640 195",2,None,"feelers",6),
      P("Right feeler","M 754 267 C 769 228 792 203 818 183",2,None,"feelers",6),
      P("Left sensing tip","M 628 192 C 629 179 644 172 654 180 C 670 189 653 208 641 207 C 633 206 627 202 628 192 Z",2,"#82c6a3","feelers",4),
      P("Right sensing tip","M 807 185 C 808 172 825 167 835 177 C 845 188 827 201 818 198 C 809 196 806 190 807 185 Z",2,"#82c6a3","feelers",4),
      P("Eye","M 744 307 C 739 291 722 288 713 301 C 702 318 719 339 735 330 C 745 325 748 316 744 307 Z",2,"#213b46","body",4),
      P("Eye glint","M 718 305 Q 729 295 733 306 Q 735 318 723 319 Q 715 315 718 305 Z",2,"#ffffff","body",0),
      P("Smile","M 749 370 Q 766 383 783 367",2,None,"body",4),
      P("Cheek","M 694 352 C 687 340 709 333 720 344 C 730 355 707 362 694 352 Z",2,"#ed9ca9","body",0),
    ],["Draw the snail's curved body","Draw its shell and spiral","Add feelers and face"]

def jellyfish():
    parts=[]
    for i,(x,shift) in enumerate([(310,-32),(395,18),(482,-8),(564,21),(640,30)]):
        y=625+18*math.sin(i*1.8)
        d=f"M {x-13} 365 C {x-30} 443 {x+shift-25} 467 {x-13} 510 C {x+5} 555 {x+shift-20} {y-42} {x+shift} {y} C {x+shift+19} {y-26} {x+40} 558 {x+15} 505 C {x+7} 461 {x+40} 410 {x+15} 370 Z"
        parts.append(P(f"Tentacle {i+1}",d,1,"#b798d8",f"tentacle{i}",4))
    parts += [
      P("Soft bell","M 206 345 C 203 218 305 144 457 145 C 614 144 724 237 717 345 C 711 378 671 393 628 385 C 582 419 536 401 493 391 C 437 420 390 403 344 391 C 298 406 245 388 220 367 C 212 360 208 352 206 345 Z",0,"#bca2e2"),
      P("Bell rim","M 214 342 C 300 369 364 365 460 359 C 549 353 641 372 713 339 C 708 380 666 393 628 385 C 582 419 536 401 493 391 C 437 420 390 403 344 391 C 298 406 245 388 220 367 Z",2,"#eed6ee","body",4),
      P("Left eye","M 342 280 C 348 260 373 260 382 276 C 389 294 378 313 360 313 C 345 312 337 293 342 280 Z",2,"#273851","body",4),
      P("Right eye","M 530 280 C 536 260 561 260 570 276 C 577 294 566 313 548 313 C 533 312 525 293 530 280 Z",2,"#273851","body",4),
      P("Left glint","M 351 275 Q 361 265 368 276 Q 371 287 359 288 Q 348 285 351 275 Z",2,"#ffffff","body",0),
      P("Right glint","M 539 275 Q 549 265 556 276 Q 559 287 547 288 Q 536 285 539 275 Z",2,"#ffffff","body",0),
      P("Smile","M 430 320 Q 458 348 484 320",2,None,"body",5),
      P("Bell light","M 246 272 C 291 188 378 168 426 169 C 363 187 308 221 273 273 Z",2,"#eadcf8","body",0),
    ]
    return parts,["Draw the soft bell","Add the flowing tentacles","Finish its face and bell rim"]

def ladybug():
    legs=[]
    for i,(a,b,c,d) in enumerate([(320,300,208,262),(285,385,160,393),(314,468,212,535),(626,300,743,262),(660,385,785,393),(632,468,740,535)]):
        mid=(a+c)/2
        legs.append(P(f"Leg {i+1}",f"M {a} {b} Q {mid} {b-18} {mid-8 if i<3 else mid+8} {(b+d)/2} Q {c+12 if i<3 else c-12} {d+3} {c} {d}",1,None,f"leg{i}",9))
    return legs+[
      P("Head","M 352 238 C 336 170 385 112 461 110 C 534 104 598 157 590 236 C 554 265 391 267 352 238 Z",1,"#344857"),
      P("Abdomen","M 473 223 C 331 205 270 294 274 405 C 278 515 369 587 473 582 C 585 584 670 512 674 405 C 678 295 606 207 473 223 Z",0,"#3b4b50"),
      P("Left elytron","M 473 218 C 378 205 301 262 278 345 C 259 424 286 487 340 535 C 380 570 430 586 473 569 C 464 464 464 325 473 218 Z",0,"#e66556","wingL",6),
      P("Right elytron","M 473 218 C 568 205 645 262 668 345 C 687 424 660 487 606 535 C 566 570 516 586 473 569 C 482 464 482 325 473 218 Z",0,"#ee785d","wingR",6),
      P("Left antenna","M 418 130 Q 396 83 367 76",1,None,"body",5),
      P("Right antenna","M 530 130 Q 554 83 583 76",1,None,"body",5),
      P("Left upper spot","M 335 306 C 352 286 383 293 396 315 C 410 342 389 362 365 360 C 338 358 323 330 335 306 Z",2,"#26394a","wingL",3),
      P("Left lower spot","M 365 435 Q 392 415 411 445 Q 422 470 396 485 Q 367 495 350 471 Q 341 450 365 435 Z",2,"#26394a","wingL",3),
      P("Right upper spot","M 611 306 C 594 286 563 293 550 315 C 536 342 557 362 581 360 C 608 358 623 330 611 306 Z",2,"#26394a","wingR",3),
      P("Right lower spot","M 581 435 Q 554 415 535 445 Q 524 470 550 485 Q 579 495 596 471 Q 605 450 581 435 Z",2,"#26394a","wingR",3),
      P("Eye left","M 425 166 Q 406 160 405 178 Q 408 193 425 186 Q 439 177 425 166 Z",2,"#fff6e9","body",3),
      P("Eye right","M 519 166 Q 538 160 539 178 Q 536 193 519 186 Q 505 177 519 166 Z",2,"#fff6e9","body",3),
      P("Wing sheen","M 304 354 C 319 279 383 241 440 239 C 384 262 346 297 320 365 Z",2,"#f5ab8f","wingL",0),
      P("Wing sheen right","M 642 354 C 627 279 563 241 506 239 C 562 262 600 297 626 365 Z",2,"#f8b29c","wingR",0),
    ],["Draw the shaped wing covers","Add head, legs and antennae","Draw the spots and eyes"]

def octopus():
    out=[]
    for i,c in enumerate([278,332,386,440,494,548,602,656]):
        end=c+(i-3.5)*41;y=570+int(42*math.cos(i*1.45))
        d=f"M {c-34} 352 C {c-40} 423 {end-73} {y-60} {end-29} {y} C {end-8} {y+27} {end+47} {y+11} {end+38} {y-24} C {end+20} {y-5} {c+40} 437 {c+32} 355 Z"
        out.append(P(f"Arm {i+1}",d,1,"#c8759f",f"arm{i}",5))
    out += [
      P("Head silhouette","M 228 339 C 210 223 299 127 439 118 C 583 99 704 183 718 303 C 730 390 670 430 561 435 C 444 444 331 428 267 389 C 243 375 231 359 228 339 Z",0,"#dc90bc"),
      P("Left eye","M 339 301 C 332 278 353 261 375 268 C 393 275 397 297 383 313 C 365 329 347 320 339 301 Z",2,"#26354c","body",4),
      P("Right eye","M 538 301 C 531 278 552 261 574 268 C 592 275 596 297 582 313 C 564 329 546 320 538 301 Z",2,"#26354c","body",4),
      P("Left glint","M 351 282 Q 363 272 370 285 Q 371 298 359 299 Q 348 294 351 282 Z",2,"#ffffff","body",0),
      P("Right glint","M 550 282 Q 562 272 569 285 Q 570 298 558 299 Q 547 294 550 282 Z",2,"#ffffff","body",0),
      P("Smile","M 426 349 Q 461 386 499 348",2,None,"body",5),
      P("Head sheen","M 260 263 C 291 186 374 146 437 144 C 377 164 310 211 284 266 Z",2,"#f2bad7","body",0),
    ]
    return out,["Draw the octopus head","Add eight curved arms","Finish the eyes and smile"]

def bird():
    return [
      P("Body silhouette","M 206 423 C 202 349 249 272 330 240 C 406 210 510 224 574 281 C 625 327 643 396 616 454 C 585 520 502 551 414 538 C 321 526 237 492 206 423 Z",0,"#e7b66d"),
      P("Tail feathers","M 252 445 C 207 470 166 504 132 540 C 190 534 240 513 286 478 Z",1,"#d9955e","tail"),
      P("Far wing","M 350 345 C 387 270 490 257 548 316 C 582 350 574 414 526 447 C 467 483 393 438 350 345 Z",1,"#c98654","wing"),
      P("Near wing","M 337 342 C 376 300 453 293 500 331 C 534 360 521 414 477 442 C 425 475 360 426 337 342 Z",1,"#d99a60","wing"),
      P("Wing feather line","M 365 355 C 402 376 436 401 473 431",2,None,"wing",4),
      P("Wing feather two","M 389 331 C 427 351 466 381 496 408",2,None,"wing",4),
      P("Beak","M 577 352 C 626 344 664 359 687 380 C 655 393 616 392 581 380 Z",1,"#e99a48","body"),
      P("Lower beak","M 584 382 Q 632 401 671 387 Q 642 421 600 408 Z",1,"#d9873d","body",4),
      P("Leg near","M 420 520 C 416 557 413 576 393 590 M 393 590 L 370 596 M 393 590 L 405 608",2,None,"body",7),
      P("Leg far","M 493 526 C 495 558 505 575 522 590 M 522 590 L 544 595 M 522 590 L 510 608",2,None,"body",7),
      P("Eye","M 565 323 C 563 307 577 296 591 302 C 606 308 608 327 596 337 C 581 347 567 337 565 323 Z",2,"#26394a","body",4),
      P("Eye sparkle","M 577 309 Q 586 303 590 312 Q 591 320 582 320 Q 575 317 577 309 Z",2,"#ffffff","body",0),
      P("Cheek","M 603 363 C 615 352 633 359 633 371 C 630 384 611 386 602 375 Z",2,"#efaa9d","body",0),
      P("Body sheen","M 248 372 C 279 290 355 252 424 253 C 356 276 300 324 275 391 Z",2,"#f4d49b","body",0),
    ],["Draw the bird's rounded body","Add its wings, tail and beak","Finish the feet and friendly face"]


def race():
    parts=[
      P("Circuit surface","M 82 164 C 82 145 98 132 118 132 L 910 132 C 930 132 946 148 946 168 L 946 692 C 946 712 930 728 910 728 L 118 728 C 98 728 82 712 82 692 Z",0,"#394953","track",0),
      P("Circuit outer line","M 118 146 L 910 146 Q 932 146 932 168 L 932 692 Q 932 714 910 714 L 118 714 Q 96 714 96 692 L 96 168 Q 96 146 118 146 Z",0,None,"track",7),
      P("Lane divider upper","M 112 350 L 920 350",0,None,"track",5),
      P("Lane divider lower","M 112 530 L 920 530",0,None,"track",5),
      P("Finish line","M 838 155 L 838 704",0,None,"track",8),
    ]
    for y in (350,530):
        for x in range(135,835,92):
            parts.append(P("Lane dash",f"M {x} {y} L {x+48} {y}",0,None,"track",5))
    for row in range(8):
        for col in range(2):
            x=827+col*12; y=170+row*64
            color="#f8f6ed" if (row+col)%2==0 else "#263944"
            parts.append(P("Finish checker",f"M {x} {y} L {x+12} {y} L {x+12} {y+32} L {x} {y+32} Z",0,color,"track",0))
    def car(prefix,x,y,body,glass,accent):
        g="race_"+prefix
        def path(name,d,stage,fill=None,group=g,width=5):
            parts.append(P(name,d,stage,fill,group,width))
        path(prefix+" spoiler",f"M {x+22} {y+42} L {x+22} {y+15} L {x+57} {y+15} L {x+57} {y+39} Z",1,accent)
        path(prefix+" body",f"M {x+5} {y+72} C {x+10} {y+51} {x+31} {y+43} {x+63} {y+40} L {x+91} {y+13} C {x+101} {y+5} {x+143} {y+5} {x+155} {y+17} L {x+184} {y+43} L {x+207} {y+49} Q {x+219} {y+54} {x+219} {y+69} L {x+216} {y+83} L {x+8} {y+83} Z",1,body,g,7)
        path(prefix+" windshield",f"M {x+82} {y+39} L {x+101} {y+17} Q {x+108} {y+12} {x+122} {y+14} L {x+140} {y+39} Z",2,glass)
        path(prefix+" rear window",f"M {x+147} {y+39} L {x+132} {y+15} Q {x+144} {y+15} {x+153} {y+24} L {x+171} {y+41} Z",2,glass)
        path(prefix+" racing stripe",f"M {x+10} {y+57} Q {x+89} {y+51} {x+203} {y+58} L {x+205} {y+65} Q {x+95} {y+59} {x+8} {y+65} Z",2,accent,g,0)
        path(prefix+" front light",f"M {x+193} {y+52} Q {x+207} {y+52} {x+212} {y+59} L {x+194} {y+59} Z",2,"#fff1c6")
        path(prefix+" rear light",f"M {x+8} {y+55} L {x+21} {y+52} L {x+22} {y+62} L {x+8} {y+62} Z",2,"#ffddd1")
        for label,cx in (("front",x+169),("rear",x+49)):
            wheel_group=g+"_spoke_"+label
            path(prefix+" "+label+" tyre",f"M {cx-23} {y+82} C {cx-23} {y+66} {cx-11} {y+58} {cx} {y+58} C {cx+15} {y+58} {cx+24} {y+69} {cx+23} {y+83} C {cx+22} {y+98} {cx+10} {y+105} {cx-4} {y+103} C {cx-17} {y+102} {cx-24} {y+94} {cx-23} {y+82} Z",2,"#26333b",g,5)
            path(prefix+" "+label+" hub",f"M {cx-10} {y+82} C {cx-10} {y+75} {cx-5} {y+71} {cx} {y+71} C {cx+7} {y+71} {cx+11} {y+76} {cx+10} {y+83} C {cx+9} {y+90} {cx+4} {y+93} {cx-2} {y+92} C {cx-8} {y+91} {cx-11} {y+87} {cx-10} {y+82} Z",2,"#dbe3df",g,3)
            path(prefix+" "+label+" spokes",f"M {cx} {y+72} L {cx} {y+92} M {cx-9} {y+82} L {cx+9} {y+82} M {cx-7} {y+75} L {cx+7} {y+89} M {cx+7} {y+75} L {cx-7} {y+89}",2,"#dbe3df",wheel_group,3)
    car("red",120,205,"#e75e58","#b9e3ec","#fff1d5")
    car("blue",300,385,"#4e9fd0","#d4edf0","#f8d77c")
    car("gold",480,565,"#e9b84f","#c9e6ec","#fff2d3")
    return parts,["Draw the racing circuit","Sketch three streamlined race cars","Add windows, wheels and racing details"]

CATALOG={"race":("Grand Prix Showdown",race), "whale":("Little whale",whale),"snail":("Garden snail",snail),
         "turtle":("Sea turtle",turtle),"jellyfish":("Jellyfish",jellyfish),
         "ladybug":("Ladybug",ladybug),"octopus":("Little octopus",octopus),"bird":("Little bird",bird)}

def rotate(points,center,angle):
    q=points-np.asarray(center)
    c,s=math.cos(angle),math.sin(angle)
    return q@np.array([[c,s],[-s,c]])+center

def motion(topic,p,group,t):
    # Every animation starts at the completed drawing's exact pose.
    fade=min(1,t/1.0); a=math.sin(TAU*t/1.8)*fade
    p=p.copy(); x,y=p[:,0].copy(),p[:,1].copy()
    if topic=="whale":
        if group=="tail":p=rotate(p,(778,310),.16*a)
        if group=="flipper":p=rotate(p,(477,445),.16*math.sin(TAU*t/2.2)*fade)
        p[:,0]+=28*math.sin(t*1.1)*fade
        p[:,1]+=19*math.sin(t*1.6)*fade
    elif topic=="turtle":
        if group=="front":p=rotate(p,(537,442),.27*a)
        if group=="back":p=rotate(p,(610,430),-.22*a)
        p[:,0]+=24*math.sin(t*.9)*fade;p[:,1]+=17*math.sin(t*1.5)*fade
    elif topic=="snail":
        if group=="feelers":p=rotate(p,(755,302),.1*a)
        p[:,0]+=min(t/10,1)*65;p[:,1]+=5*math.sin(t*4)*fade
    elif topic=="jellyfish":
        if group.startswith("tentacle"):
            j=int(group[-1]);p[:,0]+=24*np.clip((y-380)/300,0,1)*np.sin(y/65+3*t+j)*fade
        p[:,0]=460+(p[:,0]-460)*(1+.045*a)
        p[:,1]+=25*math.sin(t*1.6)*fade
    elif topic=="ladybug":
        if group.startswith("leg"):
            j=int(group[-1]);p[:,1]+=15*np.sin(t*6+j)*np.clip(abs(x-473)/270,0,1)*fade
        if group=="wingL":p=rotate(p,(473,220),-.17*max(0,a))
        if group=="wingR":p=rotate(p,(473,220),.17*max(0,a))
        p[:,0]+=30*math.sin(t*1.3)*fade;p[:,1]+=12*math.sin(t*2)*fade
    elif topic=="octopus":
        if group.startswith("arm"):
            j=int(group[3:]);p[:,0]+=21*np.clip((y-370)/240,0,1)*np.sin(3*t+y/65+j)*fade
        p[:,1]+=21*math.sin(t*1.5)*fade
    elif topic=="bird":
        if group=="wing":p=rotate(p,(420,355),.28*math.sin(TAU*t/1.35)*fade)
        if group=="tail":p=rotate(p,(270,455),.07*a)
        p[:,1]+=7*math.sin(t*2.2)*fade
    elif group.startswith("race_"):
        lane=group.split("_")[1]
        speed={"red":30,"blue":25,"gold":20}[lane]
        if "_spoke_" in group:
            wheel_x={"red":120+169,"blue":300+169,"gold":480+169}[lane] if "front" in group else {"red":120+49,"blue":300+49,"gold":480+49}[lane]
            wheel_y={"red":205+82,"blue":385+82,"gold":565+82}[lane]
            p=rotate(p,(wheel_x,wheel_y),-t*5)
        p[:,0]+=speed*t
        p[:,1]+=2.5*math.sin(t*5+(0 if lane=="red" else 1.2 if lane=="blue" else 2.4))*fade
    return p

def variant(parts,edition,topic):
    if edition==1:return parts
    # Variation changes actual geometry as well as colour, keeping the same
    # recognizable subject. A topic is not repeated within the initial cycle.
    rng=random.Random(f"{topic}:{edition}")
    sx=rng.uniform(.91,1.02);sy=rng.uniform(.9,1.07)
    hue=rng.uniform(-.09,.09)
    import colorsys
    result=[]
    for part in parts:
        fill=part.fill
        if fill and fill!=INK:
            r,g,b=tuple(int(fill[i:i+2],16)/255 for i in (1,3,5))
            h,s,v=colorsys.rgb_to_hsv(r,g,b);r,g,b=colorsys.hsv_to_rgb((h+hue)%1,s,v)
            fill="#%02x%02x%02x"%(round(r*255),round(g*255),round(b*255))
        result.append((part,fill,sx,sy))
    return result

MANUAL_ONLY_TOPICS={"race"}

def choose_topic(used):
    used={x.casefold() for x in used}
    for edition in range(1,100000):
        for key,(title,_) in CATALOG.items():
            if key in MANUAL_ONLY_TOPICS:
                continue
            name=title if edition==1 else f"{title} – design {edition}"
            if name.casefold() not in used and f"simple:{key}:{edition}" not in used:
                return key,edition,name
    raise RuntimeError("No unused design")

def render(topic,edition,title,output="video.mp4",preview=False):
    parts,labels=CATALOG[topic][1]()
    variants=variant(parts,edition,topic)
    if edition==1:variants=[(p,p.fill,1.,1.) for p in parts]
    data=[]
    for p,fill,sx,sy in variants:
        q=sample_path(p.path)
        q[:,0]=480+(q[:,0]-480)*sx;q[:,1]=380+(q[:,1]-380)*sy
        data.append((p,q,fill))
    # Follow only lines that remain visible in the completed drawing.
    # Hidden attachment edges (beneath the body or a fin) never appear as
    # confusing construction marks. Colour-only shine shapes are excluded.
    coverage=np.zeros((AH,AW),np.uint8)
    visible=[]
    for part,q,fill in reversed(data):
        if part.width>0:
            coords=np.clip(np.rint(q).astype(np.int32),[0,0],[AW-1,AH-1])
            clear=coverage[coords[:,1],coords[:,0]]==0
            limits=np.flatnonzero(np.diff(np.r_[False,clear,False]))
            segments=[q[a:b] for a,b in zip(limits[::2],limits[1::2]) if b-a>=3]
            visible.insert(0,(part,segments))
        if fill and part.width>0:
            mask=np.zeros((AH,AW),np.uint8)
            cv2.fillPoly(mask,[np.rint(q).astype(np.int32)],255)
            coverage|=cv2.erode(mask,np.ones((3,3),np.uint8))
    stages=[];clock=0.
    for index,label in enumerate(labels):
        items=[(p,q) for p,segments in visible if p.stage==index for q in segments]
        lengths=[np.linalg.norm(np.diff(q,axis=0),axis=1).sum() for _,q in items]
        # 160–200 pixels/s on large contours, at least ten seconds per stage.
        draw=max(10.,sum(lengths)/200)
        durations=np.asarray(lengths)/sum(lengths)*draw
        stages.append({"label":label,"start":clock,"draw_end":clock+draw,"end":clock+draw+3.5,
                       "items":items,"offsets":np.r_[0,np.cumsum(durations)]})
        clock+=draw+3.5
    color_start=clock;color_end=clock+14;animation_start=color_end+4;duration=animation_start+12
    frames=math.ceil(duration*FPS);duration=frames/FPS
    font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
    def page(label,step,paused=False):
        im=Image.new("RGB",(W,H),PAPER);d=ImageDraw.Draw(im)
        title_size=66
        while font(title_size).getlength(title)>W-80:title_size-=2
        d.text((W//2,207),title,font=font(title_size),fill=INK,anchor="mm")
        d.text((W//2,323),f"STEP {step} OF {len(stages)}" if step<=4 else "NOW IT MOVES!",font=font(36),fill="#67817d",anchor="mm")
        size=49
        while font(size).getlength(label)>W-80:size-=2
        d.text((W//2,400),label,font=font(size),fill=INK,anchor="mm")
        if paused:d.text((W//2,1510),"Pause and copy",font=font(43),fill="#67817d",anchor="mm")
        return im
    headers=[(page(s["label"],i+1),page(s["label"],i+1,True)) for i,s in enumerate(stages)]
    color_page=page("Colour your completed drawing",4)
    final_page=page("Your drawing is complete!",4,True)
    anim_page=page({"whale":"Watch the whale swim","turtle":"Watch the turtle paddle","snail":"Watch the snail crawl",
                    "jellyfish":"Watch the tentacles float","ladybug":"Watch its wings and legs move","octopus":"Watch all eight arms move","bird":"Watch the bird flap its wings","race":"The Grand Prix is underway!"}[topic],5)
    paper=np.array(ImageColor.getrgb(PAPER),dtype=np.uint8)
    ink_rgb=ImageColor.getrgb(INK)
    def canvas():
        return np.broadcast_to(paper,(AH,AW,3)).copy()
    def line(d,q,width,color=ink_rgb):
        if width>0 and len(q)>=2:
            cv2.polylines(d,[np.rint(q).astype(np.int32)],False,color,width,cv2.LINE_AA)
    def fill_shape(art,q,fill,shade=True):
        xy=np.rint(q).astype(np.int32)
        x0=max(0,int(xy[:,0].min())-2);x1=min(AW,int(xy[:,0].max())+3)
        y0=max(0,int(xy[:,1].min())-2);y1=min(AH,int(xy[:,1].max())+3)
        if x1<=x0 or y1<=y0:return
        h,w=y1-y0,x1-x0
        mask=np.zeros((h,w),np.uint8)
        cv2.fillPoly(mask,[xy-np.array([x0,y0])],255,lineType=cv2.LINE_AA)
        base=np.array(ImageColor.getrgb(fill),dtype=np.float32)
        if shade and w*h>1700 and 65<base.mean()<222:
            yy,xx=np.ogrid[0:1:complex(0,h),0:1:complex(0,w)]
            tone=.12-.27*(.75*yy+.25*xx)
            rgb=np.clip(base+(np.maximum(tone,0)[...,None]*(255-base))+(np.minimum(tone,0)[...,None]*base),0,255)
        else:rgb=base
        a=mask.astype(np.float32)[...,None]/255.
        art[y0:y1,x0:x1]=np.round(art[y0:y1,x0:x1]*(1-a)+rgb*a).astype(np.uint8)
    def finished(t=None):
        art=canvas()
        for part,q,fill in data:
            if t is not None:q=motion(topic,q,part.group,t)
            if fill:fill_shape(art,q,fill,shade=part.width>0)
            line(art,q,part.width)
        if t is not None and topic=="whale":
            phase=t%3.5
            if .1<phase<1.5:
                for i in range(5):
                    u=(phase-.1)/1.4
                    xx=325+(i-2)*26*u+28*math.sin(t*1.1)*min(1,t)
                    yy=152-85*math.sin(math.pi*u)-i*6+19*math.sin(t*1.6)*min(1,t)
                    cv2.ellipse(art,(round(xx),round(yy)),(5,8),i*15,0,360,(104,192,226),-1,cv2.LINE_AA)
        return Image.fromarray(art)
    outline_array=canvas()
    for stage in stages:
        for part,q in stage["items"]:line(outline_array,q,part.width)
    outline=Image.fromarray(outline_array)
    final=finished()
    outline.save("outline.png");final.save("reference.png")
    final_array=np.asarray(final,dtype=np.float32)
    # Gradual diagonal colour wash: preserve the line artwork until the
    # corresponding area is coloured, then reveal its clean original fills.
    yy,xx=np.mgrid[0:AH,0:AW]
    ramp=.56*yy/(AH-1)+.44*xx/(AW-1)
    outline_float=outline_array.astype(np.float32)
    def color_wash(progress):
        a=np.clip((progress*1.18-ramp)/.18,0,1)[...,None]
        return Image.fromarray(np.round(outline_float*(1-a)+final_array*a).astype(np.uint8))
    preview_at={int((s["draw_end"]+1)*FPS) for s in stages}|{int((color_end+1)*FPS),int((animation_start+3)*FPS),frames-1}
    proc=None if preview else subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19","-threads","4","-pix_fmt","yuv420p","-movflags","+faststart",output],stdin=subprocess.PIPE)
    try:
        for frame in range(frames):
            if preview and frame not in preview_at:continue
            t=frame/FPS
            if t<color_start:
                art=canvas();d=art
                active=next(i for i,s in enumerate(stages) if t<s["end"])
                s=stages[active];paused=t>=s["draw_end"]
                for old in stages[:active]:
                    for p,q in old["items"]:line(d,q,p.width)
                pen=None;elapsed=t-s["start"]
                for i,(p,q) in enumerate(s["items"]):
                    f=float(np.clip((elapsed-s["offsets"][i])/(s["offsets"][i+1]-s["offsets"][i]),0,1))
                    n=int(f*len(q))
                    if n>=2:line(d,q[:n],p.width)
                    if 0<f<1 and n:pen=q[n-1]
                im=headers[active][int(paused)].copy();progress=min(1,elapsed/(s["draw_end"]-s["start"]))
                im.paste(Image.fromarray(art),ORIGIN)
                if pen is not None and not paused:
                    px,py=pen+ORIGIN;pd=ImageDraw.Draw(im)
                    pd.line((px,py,px+40,py-62),fill="#b08758",width=9)
                    pd.line((px,py,px+8,py-13),fill=INK,width=4)
            elif t<color_end:
                im=color_page.copy();progress=(t-color_start)/14
                im.paste(color_wash(progress),ORIGIN)
            elif t<animation_start:
                im=final_page.copy();progress=1;im.paste(final,ORIGIN)
            else:
                im=anim_page.copy();progress=1;im.paste(finished(t-animation_start),ORIGIN)
            d=ImageDraw.Draw(im);d.rounded_rectangle((170,1630,910,1647),radius=8,fill="#e0e5df")
            if progress>0:d.rounded_rectangle((170,1630,170+int(740*min(1,progress)),1647),radius=8,fill="#66877e")
            if preview:im.save(f"step-{frame:05d}.jpg",quality=94)
            else:proc.stdin.write(im.tobytes())
        if proc:
            proc.stdin.close()
            if proc.wait():raise RuntimeError("ffmpeg failed")
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
    meta={"title":title,"id":f"simple:{topic}:{edition}","credit":"Original procedural illustration"}
    Path("reference_source.json").write_text(json.dumps(meta,indent=2))
    Path("selected_topic.txt").write_text(title)
    Path("selected_svg.txt").write_text(meta["id"])
    Path("caption.txt").write_text(f"Draw and animate a {title.lower()}! Follow each step. #Drawing #Animation #EasyDrawing #Art")
    timeline={"duration":duration,"stages":[{k:s[k] for k in ("label","start","draw_end","end")} for s in stages],
        "color_start":color_start,"color_end":color_end,"animation_start":animation_start,"final_hold":4.0,"animation_end":duration}
    Path("tutorial_timeline.json").write_text(json.dumps(timeline,indent=2))
    print(f"{title}: {duration:.1f}s, {len(stages)} drawing stages and 12s animated finish",flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--topic",choices=list(CATALOG))
    parser.add_argument("--edition",type=int,default=1)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--output",default="video.mp4")
    args=parser.parse_args()
    if args.topic:
        key,edition=args.topic,args.edition
        title=CATALOG[key][0]+(f" – design {edition}" if edition>1 else "")
    else:
        h=Path("world_history.json");used=json.loads(h.read_text()) if h.exists() else []
        key,edition,title=choose_topic(used)
    render(key,edition,title,args.output,args.preview)
if __name__=="__main__":main()
