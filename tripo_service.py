import os
import torch
from PIL import Image
from django.conf import settings
from tsr.system import TSR
from tsr.utils import remove_background, resize_foreground

device="cuda:0"