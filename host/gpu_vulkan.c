/* The same five functions as gpu.m, but with Vulkan. The work is SPIR-V, written by selfhost/to_spirv.plexi: first how many words there are, then the words.
 *
 * All memory that any kernel looks at has one fixed place in a list, so there is one list for the whole program and it never changes. If the card can look at the
 * memory of the program itself, nothing is copied. If it cannot, everything goes there before a trip and comes back after it. */
#include <pthread.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <vulkan/vulkan.h>
#include "gpu.h"

enum { MOST_KERNELS = 4000, MOST_SHARED = 1000, ROOM_GIVEN = 1 << 20, ROWS_TOGETHER = 64, BINDING = 33 };

typedef struct {
    VkBuffer buffer;
    VkDeviceMemory memory;
    void *seen;                     /* where the program can see it. NULL: it is the memory of the program itself */
} place_;

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER, travels = PTHREAD_MUTEX_INITIALIZER;
static pthread_t builder;
static bool has_builder;
atomic_int gpu_trips_, gpu_journeys_;
static atomic_int state;            /* 0 not asked, 1 busy, 2 ready, 3 there is no GPU, or it cannot do this */
static VkInstance instance;
static VkPhysicalDevice card;
static VkDevice device;
static VkQueue queue;
static uint32_t family;
static VkShaderModule module;
static VkDescriptorSetLayout list_layout;
static VkDescriptorPool list_pool;
static VkDescriptorSet list;
static VkPipelineLayout layout;
static VkCommandPool command_pool;
static VkCommandBuffer commands;
static VkFence fence;
static VkDeviceSize page;           /* 0: this card cannot look at memory of the program */
static uint32_t most_later;         /* how many memories a kernel may look at, if the list is filled in after it is bound (descriptor indexing). 0: not at all */
static PFN_vkGetMemoryHostPointerPropertiesEXT ask_pointer;
static place_ wrong, given, shared[MOST_SHARED];
static gpu_memory_ shares[MOST_SHARED];
static place_ other_half[MOST_SHARED];          /* load ... meanwhile: memory with two halves that swap. The card knows both, and is told which one it sees */
static void *other_start[MOST_SHARED];
static int shared_count;
static struct { char name[16]; VkPipeline pipeline; } kernels[MOST_KERNELS];
static int kernel_count;

static struct { uint32_t given_at, count, waited, *waits, room; const char *name; } trip;      /* waits: of each work the last that waited, see gpu.h */

static bool has_name(const VkExtensionProperties *all, uint32_t count, const char *name)
{
    for (uint32_t i = 0; i < count; i++) {
        if (strcmp(all[i].extensionName, name) == 0) {
            return true;
        }
    }
    return false;
}

static uint32_t kind_of_memory(uint32_t allowed, VkMemoryPropertyFlags wanted)
{
    VkPhysicalDeviceMemoryProperties has;
    vkGetPhysicalDeviceMemoryProperties(card, &has);
    for (uint32_t i = 0; i < has.memoryTypeCount; i++) {
        if ((allowed >> i & 1) && (has.memoryTypes[i].propertyFlags & wanted) == wanted) {
            return i;
        }
    }
    return UINT32_MAX;
}

/* `from` is memory of the program, or NULL for new memory that both can see */
static bool make_place(place_ *place, void *from, size_t size)
{
    VkExternalMemoryBufferCreateInfo outside = {.sType = VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO, .handleTypes = VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
    VkBufferCreateInfo info = {.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .pNext = from ? &outside : NULL, .size = size, .usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
    if (vkCreateBuffer(device, &info, NULL, &place->buffer) != VK_SUCCESS) {
        return false;
    }
    VkMemoryRequirements needs;
    vkGetBufferMemoryRequirements(device, place->buffer, &needs);
    uint32_t allowed = needs.memoryTypeBits;
    VkImportMemoryHostPointerInfoEXT it = {.sType = VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT, .handleType = VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT, .pHostPointer = from};
    if (from) {
        VkMemoryHostPointerPropertiesEXT may = {.sType = VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
        if (ask_pointer(device, it.handleType, from, &may) != VK_SUCCESS) {
            return false;
        }
        allowed &= may.memoryTypeBits;
    }
    uint32_t kind = kind_of_memory(allowed, VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VkMemoryAllocateInfo want = {.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, .pNext = from ? &it : NULL, .allocationSize = from ? size : needs.size, .memoryTypeIndex = kind};
    return kind != UINT32_MAX && vkAllocateMemory(device, &want, NULL, &place->memory) == VK_SUCCESS && vkBindBufferMemory(device, place->buffer, place->memory, 0) == VK_SUCCESS
        && (from || vkMapMemory(device, place->memory, 0, VK_WHOLE_SIZE, 0, &place->seen) == VK_SUCCESS);
}

static void drop_place(place_ *place)
{
    vkDestroyBuffer(device, place->buffer, NULL);
    vkFreeMemory(device, place->memory, NULL);
    *place = (place_){0};
}

static const char *find_card(void)
{
    VkExtensionProperties has[1000];
    uint32_t count = 1000;
    vkEnumerateInstanceExtensionProperties(NULL, &count, has);
    const char *names[2];
    uint32_t used = 0;
    bool any = has_name(has, count, "VK_KHR_portability_enumeration");      /* on a Mac Vulkan runs on top of Metal, and says that not everything is there */
    if (any) {
        names[used++] = "VK_KHR_portability_enumeration";
    }
    /* MoltenVK can build the kernels for Metal with fast math (MVK_CONFIG_FAST_MATH_ENABLED): a / b, roots, -0 and what is not a number change, and the card
     * has other bits than the cores. So never. VK_EXT_layer_settings wins over the environment, also over MVK_CONFIG_FAST_MATH_ENABLED=1 (test_vulkan tries
     * that). The environment is only for a MoltenVK that reads it late: 1.4 reads it when it is loaded */
    setenv("MVK_CONFIG_FAST_MATH_ENABLED", "0", 1);
    VkApplicationInfo about = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .pEngineName = "plexi", .apiVersion = VK_API_VERSION_1_1};
    VkInstanceCreateInfo info = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .flags = any ? 1 : 0, .pApplicationInfo = &about, .enabledExtensionCount = used, .ppEnabledExtensionNames = names};
#ifdef VK_EXT_layer_settings
    const int32_t never = 0;
    VkLayerSettingEXT no_fast_math = {.pLayerName = "MoltenVK", .pSettingName = "MVK_CONFIG_FAST_MATH_ENABLED", .type = VK_LAYER_SETTING_TYPE_INT32_EXT, .valueCount = 1, .pValues = &never};
    VkLayerSettingsCreateInfoEXT settings = {.sType = VK_STRUCTURE_TYPE_LAYER_SETTINGS_CREATE_INFO_EXT, .settingCount = 1, .pSettings = &no_fast_math};
    if (has_name(has, count, VK_EXT_LAYER_SETTINGS_EXTENSION_NAME)) {
        names[used++] = VK_EXT_LAYER_SETTINGS_EXTENSION_NAME;
        info.enabledExtensionCount = used;
        info.pNext = &settings;
    }
#endif
    if (vkCreateInstance(&info, NULL, &instance) != VK_SUCCESS) {
        return "Vulkan does not start";
    }
    VkPhysicalDevice cards[16];
    count = 16;
    vkEnumeratePhysicalDevices(instance, &count, cards);
    for (int best = 1; best >= 0 && !card; best--) {                        /* a card of its own first, then what there is */
        for (uint32_t i = 0; i < count && !card; i++) {
            VkPhysicalDeviceProperties is;
            vkGetPhysicalDeviceProperties(cards[i], &is);
            if (!best || is.deviceType == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU) {
                card = cards[i];
            }
        }
    }
    return card ? NULL : "there is no card for Vulkan";
}

static const char *open_card(void)
{
    static VkExtensionProperties has[1000];
    uint32_t count = 1000;
    vkEnumerateDeviceExtensionProperties(card, NULL, &count, has);
    const char *names[8];
    uint32_t used = 0;
    const char *needed[] = {"VK_KHR_8bit_storage", "VK_KHR_shader_float_controls"};
    for (int i = 0; i < 2; i++) {
        if (!has_name(has, count, needed[i])) {
            return needed[i];
        }
        names[used++] = needed[i];
    }
    if (has_name(has, count, "VK_KHR_portability_subset")) {
        names[used++] = "VK_KHR_portability_subset";
    }
    bool can_look = has_name(has, count, "VK_EXT_external_memory_host");
    if (can_look) {
        names[used++] = "VK_EXT_external_memory_host";
    }
    bool can_index = has_name(has, count, "VK_EXT_descriptor_indexing");      /* more memories than the card can look at otherwise: 31 on a Mac, and Quake has more */
    VkPhysicalDeviceDescriptorIndexingPropertiesEXT indexing = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DESCRIPTOR_INDEXING_PROPERTIES_EXT};
    VkPhysicalDeviceExternalMemoryHostPropertiesEXT host = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT, .pNext = can_index ? &indexing : NULL};
    VkPhysicalDeviceFloatControlsProperties floats = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FLOAT_CONTROLS_PROPERTIES, .pNext = can_look ? (void *)&host : can_index ? (void *)&indexing : NULL};
    VkPhysicalDeviceProperties2 is = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, .pNext = &floats};
    vkGetPhysicalDeviceProperties2(card, &is);
    if (!floats.shaderSignedZeroInfNanPreserveFloat32) {
        return "it does not keep what is not a number";
    }
    page = can_look && getenv("PLEXI_GPU_COPIES") == NULL ? host.minImportedHostPointerAlignment : 0;
    VkPhysicalDeviceDescriptorIndexingFeaturesEXT later = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DESCRIPTOR_INDEXING_FEATURES_EXT};
    VkPhysicalDevice8BitStorageFeatures bytes = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_8BIT_STORAGE_FEATURES, .pNext = can_index ? &later : NULL};
    VkPhysicalDeviceFeatures2 can = {.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &bytes};
    vkGetPhysicalDeviceFeatures2(card, &can);
    can_index = can_index && later.descriptorBindingStorageBufferUpdateAfterBind;
    most_later = can_index ? indexing.maxPerStageDescriptorUpdateAfterBindStorageBuffers : 0;
    if (most_later > indexing.maxPerStageUpdateAfterBindResources) {
        most_later = indexing.maxPerStageUpdateAfterBindResources;
    }
    if (can_index) {
        names[used++] = "VK_EXT_descriptor_indexing";
    }
    if (!bytes.storageBuffer8BitAccess) {
        return "it cannot work with bytes";
    }
    VkQueueFamilyProperties families[32];
    count = 32;
    vkGetPhysicalDeviceQueueFamilyProperties(card, &count, families);
    for (family = 0; family < count && !(families[family].queueFlags & VK_QUEUE_COMPUTE_BIT); family++) { }
    if (family == count) {
        return "it only draws";
    }
    later = (VkPhysicalDeviceDescriptorIndexingFeaturesEXT){.sType = later.sType, .descriptorBindingStorageBufferUpdateAfterBind = VK_TRUE};
    bytes = (VkPhysicalDevice8BitStorageFeatures){.sType = bytes.sType, .pNext = can_index ? &later : NULL, .storageBuffer8BitAccess = VK_TRUE};
    float first = 1;
    VkDeviceQueueCreateInfo line = {.sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, .queueFamilyIndex = family, .queueCount = 1, .pQueuePriorities = &first};
    VkDeviceCreateInfo info = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .pNext = &bytes, .queueCreateInfoCount = 1, .pQueueCreateInfos = &line,
                               .enabledExtensionCount = used, .ppEnabledExtensionNames = names};
    if (vkCreateDevice(card, &info, NULL, &device) != VK_SUCCESS) {
        return "it does not open";
    }
    vkGetDeviceQueue(device, family, 0, &queue);
    ask_pointer = (PFN_vkGetMemoryHostPointerPropertiesEXT)vkGetDeviceProcAddr(device, "vkGetMemoryHostPointerPropertiesEXT");
    if (!ask_pointer) {
        page = 0;
    }
    return NULL;
}

/* Every kernel is said in the first part of the code: OpEntryPoint, with its name. How many memories there are too: the highest OpDecorate Binding */
static const char *read_code(const uint32_t *code, uint32_t size)
{
    int bindings = 0;
    for (uint32_t at = 5; at < size && code[at] >> 16 != 0; at += code[at] >> 16) {
        uint32_t op = code[at] & 0xffff;
        if (op == 15 && kernel_count < MOST_KERNELS) {
            snprintf(kernels[kernel_count++].name, sizeof kernels[0].name, "%s", (const char *)&code[at + 3]);
        }
        if (op == 71 && code[at + 2] == BINDING && (int)code[at + 3] >= bindings) {
            bindings = (int)code[at + 3] + 1;
        }
    }
    if (bindings - 2 > MOST_SHARED) {
        return "there are too many memories";
    }
    VkPhysicalDeviceProperties is;
    vkGetPhysicalDeviceProperties(card, &is);
    bool is_later = (uint32_t)bindings > is.limits.maxPerStageDescriptorStorageBuffers;         /* then the list is one that is filled in after it is bound */
    if (is_later && (uint32_t)bindings > most_later) {
        return "it cannot look at so many memories at once";
    }
    static VkDescriptorSetLayoutBinding places[MOST_SHARED + 2];
    static VkDescriptorBindingFlagsEXT how[MOST_SHARED + 2];
    for (int i = 0; i < bindings; i++) {
        places[i] = (VkDescriptorSetLayoutBinding){.binding = (uint32_t)i, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .descriptorCount = 1, .stageFlags = VK_SHADER_STAGE_COMPUTE_BIT};
        how[i] = VK_DESCRIPTOR_BINDING_UPDATE_AFTER_BIND_BIT_EXT;
    }
    VkDescriptorSetLayoutBindingFlagsCreateInfoEXT flags = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_BINDING_FLAGS_CREATE_INFO_EXT, .bindingCount = (uint32_t)bindings, .pBindingFlags = how};
    VkDescriptorSetLayoutCreateInfo set = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO, .pNext = is_later ? &flags : NULL,
                                           .flags = is_later ? VK_DESCRIPTOR_SET_LAYOUT_CREATE_UPDATE_AFTER_BIND_POOL_BIT_EXT : 0, .bindingCount = (uint32_t)bindings, .pBindings = places};
    VkPushConstantRange push = {.stageFlags = VK_SHADER_STAGE_COMPUTE_BIT, .size = 8};
    VkPipelineLayoutCreateInfo whole = {.sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO, .setLayoutCount = 1, .pSetLayouts = &list_layout, .pushConstantRangeCount = 1, .pPushConstantRanges = &push};
    VkDescriptorPoolSize room = {.type = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .descriptorCount = (uint32_t)bindings};
    VkDescriptorPoolCreateInfo pool = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO, .flags = is_later ? VK_DESCRIPTOR_POOL_CREATE_UPDATE_AFTER_BIND_BIT_EXT : 0,
                                       .maxSets = 1, .poolSizeCount = 1, .pPoolSizes = &room};
    VkShaderModuleCreateInfo text = {.sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = size * 4, .pCode = code};
    VkCommandPoolCreateInfo keeps = {.sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, .flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, .queueFamilyIndex = family};
    VkFenceCreateInfo done = {.sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    if (vkCreateDescriptorSetLayout(device, &set, NULL, &list_layout) != VK_SUCCESS || vkCreatePipelineLayout(device, &whole, NULL, &layout) != VK_SUCCESS ||
        vkCreateDescriptorPool(device, &pool, NULL, &list_pool) != VK_SUCCESS || vkCreateShaderModule(device, &text, NULL, &module) != VK_SUCCESS ||
        vkCreateCommandPool(device, &keeps, NULL, &command_pool) != VK_SUCCESS || vkCreateFence(device, &done, NULL, &fence) != VK_SUCCESS ||
        !make_place(&wrong, NULL, 4) || !make_place(&given, NULL, ROOM_GIVEN)) {
        return "it does not take the work";
    }
    VkDescriptorSetAllocateInfo one = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO, .descriptorPool = list_pool, .descriptorSetCount = 1, .pSetLayouts = &list_layout};
    VkCommandBufferAllocateInfo lists = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, .commandPool = command_pool, .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = 1};
    if (vkAllocateDescriptorSets(device, &one, &list) != VK_SUCCESS || vkAllocateCommandBuffers(device, &lists, &commands) != VK_SUCCESS) {
        return "it has no room";
    }
    for (int i = 0; i < kernel_count; i++) {
        VkComputePipelineCreateInfo info = {.sType = VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO, .flags = VK_PIPELINE_CREATE_DISPATCH_BASE, .layout = layout,
            .stage = {.sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_COMPUTE_BIT, .module = module, .pName = kernels[i].name}};
        if (vkCreateComputePipelines(device, VK_NULL_HANDLE, 1, &info, NULL, &kernels[i].pipeline) != VK_SUCCESS) {
            return "it does not understand the work";
        }
    }
    return NULL;
}

static void *build(void *code)
{
    const uint32_t *words = code;
    const char *why = find_card();
    if (!why) {
        why = open_card();
    }
    if (!why) {
        why = read_code(words + 1, words[0]);
    }
    if (why) {
        fprintf(stderr, "no GPU for this program, so the cores do everything. %s\n", why);
    }
    atomic_store(&state, why ? 3 : 2);
    return NULL;
}

bool gpu_ready_(const char *code, bool waits)
{
    int now = atomic_load(&state);
    if (now >= 2) {
        return now == 2;
    }
    pthread_mutex_lock(&lock);
    if (atomic_load(&state) == 0) {
        atomic_store(&state, 1);
        if (waits) {
            build((void *)(uintptr_t)code);
        } else if (pthread_create(&builder, NULL, build, (void *)(uintptr_t)code) != 0) {
            atomic_store(&state, 3);
        } else {
            has_builder = true;
        }
    }
    pthread_mutex_unlock(&lock);
    return atomic_load(&state) == 2;
}

static void give_up(const char *what)
{
    fprintf(stderr, "the GPU did not finish %s: %s\n", trip.name ? trip.name : "", what);
    exit(1);
}

/* The first time: the list of all memory */
static void make_list(const gpu_work_ *work)
{
    static VkDescriptorBufferInfo where[MOST_SHARED + 2];
    static VkWriteDescriptorSet writes[MOST_SHARED + 2];
    where[0] = (VkDescriptorBufferInfo){wrong.buffer, 0, VK_WHOLE_SIZE};
    where[1] = (VkDescriptorBufferInfo){given.buffer, 0, VK_WHOLE_SIZE};
    for (int i = 0; i < work->count; i++) {
        gpu_memory_ memory = work->memories[i];
        size_t size = page ? (memory.size + page - 1) / page * page : memory.size;
        if (page && !((uintptr_t)memory.start % page == 0 && make_place(&shared[i], memory.start, size))) {
            page = 0;                                   /* then the ones that it could see get copied too */
            for (int k = 0; k <= i; k++) {
                drop_place(&shared[k]);
            }
            i = -1;
            continue;
        }
        if (!page && !make_place(&shared[i], NULL, size)) {
            give_up("there is no room for all memory");
        }
        shares[i] = memory;
        where[i + 2] = (VkDescriptorBufferInfo){shared[i].buffer, 0, VK_WHOLE_SIZE};
    }
    shared_count = work->count;
    for (int i = 0; i < shared_count + 2; i++) {
        writes[i] = (VkWriteDescriptorSet){.sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = list, .dstBinding = (uint32_t)i, .descriptorCount = 1,
                                           .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .pBufferInfo = &where[i]};
    }
    vkUpdateDescriptorSets(device, (uint32_t)shared_count + 2, writes, 0, NULL);
}

/* A half that swapped since the last trip: from now on the card looks at that one. Copies go to and from it, or the card sees it where it is */
static void follow_halves(const gpu_work_ *work)
{
    for (int i = 0; i < shared_count && i < work->count; i++) {
        gpu_memory_ memory = work->memories[i];
        if (memory.start == shares[i].start) {
            continue;
        }
        if (page) {
            place_ was = shared[i];
            void *was_start = shares[i].start;
            shared[i] = other_half[i];
            other_half[i] = was;
            if (other_start[i] != memory.start) {
                if (shared[i].buffer) {
                    drop_place(&shared[i]);
                }
                if (!make_place(&shared[i], memory.start, (memory.size + page - 1) / page * page)) {
                    give_up("the other half cannot be seen");
                }
            }
            other_start[i] = was_start;
            VkDescriptorBufferInfo where = {shared[i].buffer, 0, VK_WHOLE_SIZE};
            VkWriteDescriptorSet write = {.sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = list, .dstBinding = (uint32_t)i + 2, .descriptorCount = 1,
                                          .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .pBufferInfo = &where};
            vkUpdateDescriptorSets(device, 1, &write, 0, NULL);
        }
        shares[i] = memory;
    }
}

/* One trip at a time: files that run together wait for each other here */
void gpu_begin_(void)
{
    pthread_mutex_lock(&travels);
    trip.given_at = trip.count = 0;
    *(uint32_t *)wrong.seen = 0;
}

static void wait_for_the_one_before(VkAccessFlags reads, VkPipelineStageFlags stage)
{
    VkMemoryBarrier barrier = {.sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER, .srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT, .dstAccessMask = reads};
    vkCmdPipelineBarrier(commands, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, stage, 0, 1, &barrier, 0, NULL, 0, NULL);
}

void gpu_add_(const char *code, const gpu_work_ *work)
{
    (void)code;
    if (trip.count++ == 0) {
        if (!shared_count) {
            make_list(work);
        }
        follow_halves(work);
        VkCommandBufferBeginInfo begin = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO, .flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
        vkBeginCommandBuffer(commands, &begin);
        vkCmdBindDescriptorSets(commands, VK_PIPELINE_BIND_POINT_COMPUTE, layout, 0, 1, &list, 0, NULL);
    } else if (!work->goes_along) {
        wait_for_the_one_before(VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_SHADER_WRITE_BIT, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT);
    }
    trip.waited = work->goes_along && trip.count > 1 ? trip.waited : trip.count;
    if (trip.count > trip.room) {
        trip.room = trip.count * 2;
        trip.waits = realloc(trip.waits, trip.room * sizeof *trip.waits);
    }
    trip.waits[trip.count - 1] = trip.waited;
    trip.name = work->name;
    if (work->rows <= 0) {
        return;
    }
    if (trip.given_at + work->given_size > ROOM_GIVEN) {
        give_up("too much goes along in one trip");
    }
    memcpy((char *)given.seen + trip.given_at, work->given, work->given_size);
    uint32_t push[2] = {trip.given_at / 4, trip.count};
    trip.given_at += (uint32_t)work->given_size;
    for (int i = 0; i < kernel_count; i++) {
        if (strcmp(kernels[i].name, work->name) == 0) {
            vkCmdBindPipeline(commands, VK_PIPELINE_BIND_POINT_COMPUTE, kernels[i].pipeline);
            vkCmdPushConstants(commands, layout, VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof push, push);
            /* a card can count to 65535 groups in one direction, so many rows go in more pieces */
            uint32_t groups = ((uint32_t)work->rows + ROWS_TOGETHER - 1) / ROWS_TOGETHER;
            for (uint32_t from = 0; from < groups; from += 65535) {
                vkCmdDispatchBase(commands, from, 0, 0, groups - from < 65535 ? groups - from : 65535, 1, 1);
            }
            return;
        }
    }
    give_up("there is no such kernel");
}

int32_t gpu_end_(void)
{
    wait_for_the_one_before(VK_ACCESS_HOST_READ_BIT, VK_PIPELINE_STAGE_HOST_BIT);
    vkEndCommandBuffer(commands);
    for (int i = 0; !page && i < shared_count; i++) {
        memcpy(shared[i].seen, shares[i].start, shares[i].size);
    }
    VkSubmitInfo submit = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = 1, .pCommandBuffers = &commands};
    if (vkQueueSubmit(queue, 1, &submit, fence) != VK_SUCCESS || vkWaitForFences(device, 1, &fence, VK_TRUE, UINT64_MAX) != VK_SUCCESS) {
        give_up("it stopped");
    }
    vkResetFences(device, 1, &fence);
    for (int i = 0; !page && i < shared_count; i++) {
        memcpy(shares[i].start, shared[i].seen, shares[i].size);
    }
    uint32_t bad = *(uint32_t *)wrong.seen;
    int count = (int)trip.count;
    pthread_mutex_unlock(&travels);
    atomic_fetch_add(&gpu_trips_, count);
    atomic_fetch_add(&gpu_journeys_, 1);
    return bad ? (int32_t)trip.waits[bad - 1] - 1 : INT32_MAX;
}

void gpu_stop_(void)
{
    if (has_builder) {
        pthread_join(builder, NULL);
        has_builder = false;
    }
    if (atomic_load(&state) == 2) {
        vkDeviceWaitIdle(device);
        for (int i = 0; i < kernel_count; i++) {
            vkDestroyPipeline(device, kernels[i].pipeline, NULL);
        }
        for (int i = 0; i < shared_count; i++) {
            drop_place(&shared[i]);
        }
        drop_place(&wrong);
        drop_place(&given);
        vkDestroyFence(device, fence, NULL);
        vkDestroyCommandPool(device, command_pool, NULL);
        vkDestroyShaderModule(device, module, NULL);
        vkDestroyDescriptorPool(device, list_pool, NULL);
        vkDestroyPipelineLayout(device, layout, NULL);
        vkDestroyDescriptorSetLayout(device, list_layout, NULL);
        vkDestroyDevice(device, NULL);
        vkDestroyInstance(instance, NULL);
        card = NULL;
        kernel_count = shared_count = 0;
    }
    atomic_store(&state, 0);
}
