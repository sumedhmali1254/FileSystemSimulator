"""
Bridge between Python GUI and Pure Python filesystem backend.
"""

from typing import List, Optional, Tuple
from backend.filesystem import FileSystem, TYPE_FREE, TYPE_FILE, TYPE_DIR
from backend.filesystem import BLOCK_FREE, BLOCK_SUPER, BLOCK_BITMAP, BLOCK_INODE, BLOCK_DATA, BLOCK_DIR
from backend.filesystem import BLOCK_SIZE, TOTAL_BLOCKS, INODE_COUNT, MAX_FILENAME, DIRECT_BLOCKS

class FileSystemController:
    """Controller that interfaces with Pure Python filesystem implementation"""

    def __init__(self, disk_path: str = "disk.bin"):
        self.disk_path = disk_path
        self.fs = FileSystem(disk_path)

    def is_loaded(self) -> bool:
        return True

    def get_error(self) -> str:
        return self.fs.error or "Unknown error"

    def format(self) -> bool:
        return self.fs.format()

    def mount(self) -> bool:
        return self.fs.mount()

    def unmount(self) -> bool:
        return self.fs.unmount()

    def is_mounted(self) -> bool:
        return self.fs.is_mounted()

    def create_file(self, path: str, name: str) -> Tuple[bool, str]:
        success = self.fs.create_file(path, name)
        if not success:
            return False, self.get_error()
        return True, ""

    def create_folder(self, path: str, name: str) -> Tuple[bool, str]:
        success = self.fs.create_directory(path, name)
        if not success:
            return False, self.get_error()
        return True, ""

    def delete_file(self, path: str, name: str) -> Tuple[bool, str]:
        success = self.fs.delete_file(path, name)
        if not success:
            return False, self.get_error()
        return True, ""

    def write_file(self, path: str, name: str, content: str) -> Tuple[bool, str]:
        success = self.fs.write_file(path, name, content)
        if not success:
            return False, self.get_error()
        return True, ""

    def read_file(self, path: str, name: str) -> Tuple[Optional[str], str]:
        content = self.fs.read_file(path, name)
        if content == "" and self.fs.error:
            return None, self.get_error()
        return content, ""

    def list_directory(self, path: str) -> List[dict]:
        return self.fs.list_directory(path)

    def get_fs_info(self) -> Optional[dict]:
        if not self.is_mounted():
            return None
        return self.fs.get_fs_info()

    def get_inode_info(self, inode_num: int) -> Optional[dict]:
        if not self.is_mounted():
            return None
        return self.fs.get_inode_info(inode_num)

    def get_block_info(self, block_num: int) -> Optional[dict]:
        if not self.is_mounted():
            return None
        return self.fs.get_block_info(block_num)

    def get_bitmap(self) -> List[int]:
        if not self.is_mounted():
            return []
        return self.fs.get_bitmap()

    def get_block_types(self) -> List[int]:
        if not self.is_mounted():
            return []
        return self.fs.get_block_types()

    def get_block_type_name(self, block_type: int) -> str:
        names = {
            BLOCK_FREE: "Free",
            BLOCK_SUPER: "Superblock",
            BLOCK_BITMAP: "Bitmap",
            BLOCK_INODE: "Inode Table",
            BLOCK_DATA: "Data",
            BLOCK_DIR: "Directory",
        }
        return names.get(block_type, "Unknown")

    def get_file_type_name(self, file_type: int) -> str:
        names = {
            TYPE_FREE: "Free",
            TYPE_FILE: "File",
            TYPE_DIR: "Directory",
        }
        return names.get(file_type, "Unknown")

    def rename(self, path: str, old_name: str, new_name: str) -> Tuple[bool, str]:
        success = self.fs.rename(path, old_name, new_name)
        if not success:
            return False, self.get_error()
        return True, ""

    def move(self, old_path: str, name: str, new_path: str) -> Tuple[bool, str]:
        success = self.fs.move(old_path, name, new_path)
        if not success:
            return False, self.get_error()
        return True, ""

    def find_block_owner(self, block_num: int) -> Optional[dict]:
        """Find which file/folder owns this block number"""
        if not self.is_mounted():
            return None
        for i in range(INODE_COUNT):
            info = self.fs.get_inode_info(i)
            if info and block_num in info['blocks']:
                return {"name": info['name'].strip(), "inode": i}
        return None