
import struct
from .disk import Disk, BLOCK_SIZE, TOTAL_BLOCKS

# Constants
TYPE_FREE = 0
TYPE_FILE = 1
TYPE_DIR = 2

BLOCK_FREE = 0
BLOCK_SUPER = 1
BLOCK_BITMAP = 2
BLOCK_INODE = 3
BLOCK_DATA = 4
BLOCK_DIR = 5

MAGIC_NUMBER = 0x55AA55AA
INODE_COUNT = 64
MAX_FILENAME = 12
DIRECT_BLOCKS = 8

class SuperBlock:
    """SuperBlock metadata (24 bytes)"""
    # format: magic, total_blocks, block_size, inode_count, free_blocks, free_inodes
    STRUCT_FORMAT = "<IIIIII"
    
    def __init__(self, magic=MAGIC_NUMBER, total=TOTAL_BLOCKS, size=BLOCK_SIZE, count=INODE_COUNT, free_b=0, free_i=0):
        self.magic = magic
        self.total_blocks = total
        self.block_size = size
        self.inode_count = count
        self.free_blocks = free_b
        self.free_inodes = free_i

    def pack(self) -> bytes:
        return struct.pack(self.STRUCT_FORMAT, self.magic, self.total_blocks, self.block_size, 
                           self.inode_count, self.free_blocks, self.free_inodes)

    @classmethod
    def unpack(cls, data: bytes):
        unpacked = struct.unpack(cls.STRUCT_FORMAT, data[:struct.calcsize(cls.STRUCT_FORMAT)])
        return cls(*unpacked)

class Inode:
    """Inode metadata (60 bytes)"""
    # format: inode_num, name(12s), size, type, blocks(8I), parent_inode
    STRUCT_FORMAT = f"<I{MAX_FILENAME}sII{DIRECT_BLOCKS}II"
    
    def __init__(self, inode_num=0, name="", size=0, itype=TYPE_FREE, blocks=None, parent_inode=0):
        self.inode_num = inode_num
        self.name = name
        self.size = size
        self.type = itype
        self.blocks = list(blocks) if blocks else [0] * DIRECT_BLOCKS
        self.parent_inode = parent_inode

    def pack(self) -> bytes:
        name_bytes = self.name
        if isinstance(name_bytes, str):
            name_bytes = name_bytes.encode('utf-8')
        name_bytes = name_bytes[:MAX_FILENAME]
        name_padded = name_bytes.ljust(MAX_FILENAME, b'\x00')
        return struct.pack(self.STRUCT_FORMAT, self.inode_num, name_padded, self.size, 
                           self.type, *self.blocks, self.parent_inode)

    @classmethod
    def unpack(cls, data: bytes):
        unpacked = struct.unpack(cls.STRUCT_FORMAT, data[:struct.calcsize(cls.STRUCT_FORMAT)])
        inode_num = unpacked[0]
        name = unpacked[1].rstrip(b'\x00').decode('utf-8', errors='ignore')
        size = unpacked[2]
        itype = unpacked[3]
        blocks = list(unpacked[4:4+DIRECT_BLOCKS])
        parent_inode = unpacked[4+DIRECT_BLOCKS]
        return cls(inode_num, name, size, itype, blocks, parent_inode)

class FileSystem:
    def __init__(self, disk_path: str):
        self.disk = Disk(disk_path)
        self.sb = None
        self.bitmap = []
        self.mounted = False
        self.error = ""

    def format(self) -> bool:
        """Create new filesystem"""
        if not self.disk.create():
            self.error = "Could not create disk file"
            return False
        
        if not self.disk.open():
            self.error = "Could not open disk for formatting"
            return False

        # Inode Table starts at block 2, each inode takes 1 block (since BLOCK_SIZE is 64 and Inode is 60)
        # Block 0: Superblock
        # Block 1: Bitmap
        # Blocks 2 to 2 + INODE_COUNT - 1: Inodes
        # Total reserved blocks: 2 + INODE_COUNT
        reserved = 2 + INODE_COUNT
        
        # Initialize Bitmap
        self.bitmap = [0] * TOTAL_BLOCKS
        for i in range(reserved):
            self.bitmap[i] = 1 # Mark as used
        
        # Save Bitmap to Disk
        bitmap_data = bytearray(BLOCK_SIZE)
        for i, val in enumerate(self.bitmap):
            byte_idx = i // 8
            bit_idx = i % 8
            if val:
                bitmap_data[byte_idx] |= (1 << bit_idx)
        self.disk.write_block(1, bytes(bitmap_data))

        # Initialize Inodes
        for i in range(INODE_COUNT):
            inode = Inode(inode_num=i, itype=TYPE_FREE)
            if i == 0: # Root directory
                inode.name = "/"
                inode.type = TYPE_DIR
                inode.parent_inode = 0
            self.disk.write_block(2 + i, inode.pack())

        # Initialize Superblock
        self.sb = SuperBlock(free_b=TOTAL_BLOCKS - reserved, free_i=INODE_COUNT - 1)
        self.disk.write_block(0, self.sb.pack())

        self.disk.close()
        return True

    def mount(self) -> bool:
        """Load existing filesystem"""
        if not self.disk.open():
            self.error = "Could not open disk"
            return False
        
        # Read Superblock
        sb_data = self.disk.read_block(0)
        try:
            self.sb = SuperBlock.unpack(sb_data)
        except:
            self.error = "Invalid Superblock"
            return False
            
        if self.sb.magic != MAGIC_NUMBER:
            self.error = "Not a valid filesystem (Magic mismatch)"
            return False

        # Read Bitmap
        bitmap_data = self.disk.read_block(1)
        self.bitmap = []
        for i in range(TOTAL_BLOCKS):
            byte_idx = i // 8
            bit_idx = i % 8
            self.bitmap.append(1 if (bitmap_data[byte_idx] & (1 << bit_idx)) else 0)

        self.mounted = True
        return True

    def unmount(self) -> bool:
        """Close disk and save state"""
        if not self.mounted:
            return True
        
        # Save bitmap
        bitmap_data = bytearray(BLOCK_SIZE)
        for i, val in enumerate(self.bitmap):
            byte_idx = i // 8
            bit_idx = i % 8
            if val:
                bitmap_data[byte_idx] |= (1 << bit_idx)
        self.disk.write_block(1, bytes(bitmap_data))
        
        # Save Superblock
        self.disk.write_block(0, self.sb.pack())
        
        self.disk.close()
        self.mounted = False
        return True

    def is_mounted(self) -> bool:
        return self.mounted

    def _get_inode(self, inode_num: int) -> Inode:
        data = self.disk.read_block(2 + inode_num)
        return Inode.unpack(data)

    def _save_inode(self, inode: Inode):
        self.disk.write_block(2 + inode.inode_num, inode.pack())

    def _allocate_block(self) -> int:
        for i in range(TOTAL_BLOCKS):
            if self.bitmap[i] == 0:
                self.bitmap[i] = 1
                self.sb.free_blocks -= 1
                return i
        return -1

    def _free_block(self, block_num: int):
        if block_num >= 0 and block_num < TOTAL_BLOCKS:
            if self.bitmap[block_num] == 1:
                self.bitmap[block_num] = 0
                self.sb.free_blocks += 1
                # Wipe the block
                self.disk.write_block(block_num, b"\x00" * BLOCK_SIZE)

    def _allocate_inode(self) -> int:
        for i in range(1, INODE_COUNT): # Skip root
            inode = self._get_inode(i)
            if inode.type == TYPE_FREE:
                self.sb.free_inodes -= 1
                return i
        return -1

    def _resolve_path(self, path: str) -> int:
        """Returns inode number for given path"""
        if path == "/" or not path:
            return 0
        
        parts = [p for p in path.split("/") if p]
        curr_inode_num = 0
        
        for idx, part in enumerate(parts):
            found = False
            part_clean = part.strip()
            for i in range(INODE_COUNT):
                node = self._get_inode(i)
                if node.type != TYPE_FREE and node.parent_inode == curr_inode_num and node.name.strip() == part_clean:
                    # If this is not the last part, it must be a directory
                    if idx < len(parts) - 1 and node.type != TYPE_DIR:
                        return -1
                    curr_inode_num = i
                    found = True
                    break
            if not found: return -1
            
        return curr_inode_num

    def create_file(self, path: str, name: str) -> bool:
        parent_inode_num = self._resolve_path(path)
        if parent_inode_num == -1:
            self.error = "Parent directory not found"
            return False
        
        # Check if already exists
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == parent_inode_num and node.name == name:
                self.error = "File or directory already exists"
                return False

        # Find free inode
        new_inode_num = self._allocate_inode()
        if new_inode_num == -1:
            self.error = "No free inodes available"
            return False
        
        new_inode = Inode(inode_num=new_inode_num, name=name, itype=TYPE_FILE, parent_inode=parent_inode_num)
        self._save_inode(new_inode)
        
        # Add to parent's directory blocks if needed (for small FS we just track parent_inode)
        # But we should probably mark a data block in parent if it was a real directory
        parent_node = self._get_inode(parent_inode_num)
        # For simplicity, we don't strictly require data blocks for directory listing since we scan inodes
        
        return True

    def create_directory(self, path: str, name: str) -> bool:
        parent_inode_num = self._resolve_path(path)
        if parent_inode_num == -1:
            self.error = "Parent directory not found"
            return False
        
        # Check if already exists
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == parent_inode_num and node.name == name:
                self.error = "File or directory already exists"
                return False

        new_inode_num = self._allocate_inode()
        if new_inode_num == -1:
            self.error = "No free inodes available"
            return False
            
        new_inode = Inode(inode_num=new_inode_num, name=name, itype=TYPE_DIR, parent_inode=parent_inode_num)
        # Allocate one data block for directory markers (optional but good for visualization)
        block = self._allocate_block()
        if block != -1:
            new_inode.blocks[0] = block
            self.disk.write_block(block, b"DIR_DATA")
            
        self._save_inode(new_inode)
        return True

    def _delete_inode_recursive(self, target_inode_num: int):
        inode = self._get_inode(target_inode_num)
        
        # If directory, find and delete all children first
        if inode.type == TYPE_DIR:
            for i in range(INODE_COUNT):
                child = self._get_inode(i)
                if child.type != TYPE_FREE and child.parent_inode == target_inode_num:
                    self._delete_inode_recursive(i)
        
        # Free data blocks
        for b_num in inode.blocks:
            if b_num != 0:
                self._free_block(b_num)
        
        # Free inode
        inode.type = TYPE_FREE
        inode.size = 0
        inode.name = ""
        inode.blocks = [0] * DIRECT_BLOCKS
        self._save_inode(inode)
        self.sb.free_inodes += 1

    def delete_file(self, path: str, name: str) -> bool:
        parent_inode_num = self._resolve_path(path)
        if parent_inode_num == -1:
            self.error = "Path not found"
            return False
            
        target_inode_num = -1
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == parent_inode_num and node.name == name:
                target_inode_num = i
                break
        
        if target_inode_num == -1:
            self.error = "File not found"
            return False
            
        self._delete_inode_recursive(target_inode_num)
        return True

    def write_file(self, path: str, name: str, content: str) -> bool:
        inode_num = -1
        parent_inode_num = self._resolve_path(path)
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type == TYPE_FILE and node.parent_inode == parent_inode_num and node.name == name:
                inode_num = i
                break
                
        if inode_num == -1:
            self.error = "File not found"
            return False
            
        inode = self._get_inode(inode_num)
        # Free old blocks
        for b_num in inode.blocks:
            if b_num != 0:
                self._free_block(b_num)
        
        inode.blocks = [0] * DIRECT_BLOCKS
        data = content.encode('utf-8')
        inode.size = len(data)
        
        # Write data to blocks
        blocks_needed = (len(data) + BLOCK_SIZE - 1) // BLOCK_SIZE
        if blocks_needed > DIRECT_BLOCKS:
            self.error = "File too large"
            return False
            
        for i in range(blocks_needed):
            b_num = self._allocate_block()
            if b_num == -1:
                self.error = "No free blocks"
                return False
            inode.blocks[i] = b_num
            chunk = data[i*BLOCK_SIZE : (i+1)*BLOCK_SIZE]
            self.disk.write_block(b_num, chunk)
            
        self._save_inode(inode)
        return True

    def read_file(self, path: str, name: str) -> str:
        inode_num = -1
        parent_inode_num = self._resolve_path(path)
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type == TYPE_FILE and node.parent_inode == parent_inode_num and node.name == name:
                inode_num = i
                break
        
        if inode_num == -1:
            self.error = "File not found"
            return ""
            
        inode = self._get_inode(inode_num)
        content = b""
        for b_num in inode.blocks:
            if b_num != 0:
                content += self.disk.read_block(b_num)
        
        return content[:inode.size].decode('utf-8', errors='replace')

    def list_directory(self, path: str) -> list:
        inode_num = self._resolve_path(path)
        if inode_num == -1:
            return []
            
        result = []
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == inode_num:
                # Root is special case (parent is 0, but it shouldn't list itself)
                if i == 0 and inode_num == 0: continue
                
                block_count = sum(1 for b in node.blocks if b != 0)
                result.append({
                    "name": node.name,
                    "type": node.type,
                    "size": node.size,
                    "inode_num": node.inode_num,
                    "blocks": node.blocks,
                    "block_count": block_count
                })
        return result

    def get_fs_info(self) -> dict:
        used_blocks = TOTAL_BLOCKS - self.sb.free_blocks
        used_inodes = INODE_COUNT - self.sb.free_inodes
        return {
            "total_blocks": TOTAL_BLOCKS,
            "free_blocks": self.sb.free_blocks,
            "used_blocks": used_blocks,
            "total_inodes": INODE_COUNT,
            "free_inodes": self.sb.free_inodes,
            "used_inodes": used_inodes
        }

    def get_inode_info(self, inode_num: int) -> dict:
        if inode_num < 0 or inode_num >= INODE_COUNT:
            return None
        node = self._get_inode(inode_num)
        return {
            "inode_num": node.inode_num,
            "name": node.name,
            "size": node.size,
            "type": node.type,
            "blocks": node.blocks,
            "parent_inode": node.parent_inode
        }

    def get_block_info(self, block_num: int) -> dict:
        if block_num < 0 or block_num >= TOTAL_BLOCKS:
            return None
        
        is_used = self.bitmap[block_num]
        block_type = self._determine_block_type(block_num)
        
        preview = ""
        if is_used:
            data = self.disk.read_block(block_num)
            preview = data.decode('utf-8', errors='replace').replace('\x00', '.')[:64]

        return {
            "block_num": block_num,
            "block_type": block_type,
            "is_used": is_used,
            "preview": preview
        }

    def _determine_block_type(self, block_num: int) -> int:
        if block_num == 0: return BLOCK_SUPER
        if block_num == 1: return BLOCK_BITMAP
        if 2 <= block_num < 2 + INODE_COUNT: return BLOCK_INODE
        
        # Check if it's assigned to any inode
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE:
                if block_num in node.blocks:
                    return BLOCK_DIR if node.type == TYPE_DIR else BLOCK_DATA
        
        return BLOCK_FREE

    def get_bitmap(self) -> list:
        return self.bitmap

    def get_block_types(self) -> list:
        return [self._determine_block_type(i) for i in range(TOTAL_BLOCKS)]

    def rename(self, path: str, old_name: str, new_name: str) -> bool:
        parent_inode_num = self._resolve_path(path)
        if parent_inode_num == -1:
            self.error = "Path not found"
            return False
        
        target_inode_num = -1
        old_name_clean = old_name.strip()
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == parent_inode_num and node.name.strip() == old_name_clean:
                target_inode_num = i
                break
        
        if target_inode_num == -1:
            self.error = "File or directory not found"
            return False

        # Check if new name already exists
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == parent_inode_num and node.name == new_name:
                self.error = "New name already exists"
                return False

        inode = self._get_inode(target_inode_num)
        inode.name = new_name
        self._save_inode(inode)
        return True

    def _is_descendant(self, inode_to_move: int, target_parent: int) -> bool:
        """Check if target_parent is inside inode_to_move tree"""
        curr = target_parent
        visited = set()
        while curr != -1 and curr not in visited:
            if curr == inode_to_move:
                return True
            visited.add(curr)
            if curr == 0: break # Reached root
            node = self._get_inode(curr)
            curr = node.parent_inode
        return False

    def move(self, old_path: str, name: str, new_path: str) -> bool:
        old_parent_num = self._resolve_path(old_path)
        new_parent_num = self._resolve_path(new_path)
        
        if old_parent_num == -1 or new_parent_num == -1:
            self.error = "Source or destination path not found"
            return False
            
        target_inode_num = -1
        name_clean = name.strip()
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == old_parent_num and node.name.strip() == name_clean:
                target_inode_num = i
                break
                
        if target_inode_num == -1:
            self.error = "File or directory not found"
            return False
            
        # Safety: Check if moving directory into itself or descendant
        if self._get_inode(target_inode_num).type == TYPE_DIR:
            if self._is_descendant(target_inode_num, new_parent_num):
                self.error = "Cannot move a directory into itself or its own subdirectory"
                return False
            
        # Check if target name already exists in new path (excluding itself)
        for i in range(INODE_COUNT):
            node = self._get_inode(i)
            if node.type != TYPE_FREE and node.parent_inode == new_parent_num and node.name == name and i != target_inode_num:
                self.error = "Target already exists in destination"
                return False

        inode = self._get_inode(target_inode_num)
        inode.parent_inode = new_parent_num
        self._save_inode(inode)
        return True
